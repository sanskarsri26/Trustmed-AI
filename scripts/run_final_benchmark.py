"""Run matched development questions through full TrustMedAI, baseline RAG and base LLM.

Requires the configured PostgreSQL and Voyager services. Outputs contain medical
text and should stay local. Every failed question remains in the prediction grid.
"""

import argparse
import json
from contextlib import ExitStack
from pathlib import Path
from time import perf_counter

from trustmed.evaluation.benchmark_agent import fingerprint, write_records
from trustmed.evaluation.final_adapters import GenerationBaseline, pipeline_prediction
from trustmed.evaluation.final_report import build_report


def capture(adapter, question, system):
    started = perf_counter()
    try:
        result = adapter({"question": question["question"]})
        if not isinstance(result, dict):
            raise ValueError("adapter must return an object")
    except Exception as exc:
        result = {"error": type(exc).__name__}
    return {
        **result,
        "system": system,
        "question_id": question["id"],
        "latency_ms": 1000 * (perf_counter() - started),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=Path("configs/final_evaluation_cases.json"))
    parser.add_argument("--chunks", type=Path, required=True)
    parser.add_argument("--embeddings", type=Path, required=True)
    parser.add_argument("--calibration", type=Path, required=True)
    parser.add_argument(
        "--systems",
        nargs="+",
        choices=("trustmed", "baseline_rag", "base_llm"),
        default=["trustmed", "baseline_rag", "base_llm"],
    )
    parser.add_argument("--limit", type=int)
    parser.add_argument("--with-graph", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output directory already exists")
    if len(set(args.systems)) != len(args.systems) or (args.limit is not None and args.limit < 1):
        parser.error("unique systems and a positive limit are required")
    from trustmed.db.session import session_factory
    from trustmed.orchestration.pipeline import build_pipeline
    from trustmed.orchestration.voyager import VoyagerGroundedGenerator
    from trustmed.retrieval.bm25 import BM25Retriever
    from trustmed.retrieval.config import load_retrieval_config
    from trustmed.retrieval.dense import DenseRetriever
    from trustmed.retrieval.hybrid import HybridRetriever
    from trustmed.terminology.curated import CuratedTerminology
    from trustmed.trustscore.scoring import Calibration
    from trustmed.verification.grounded import postgres_provenance

    questions = json.loads(args.cases.read_text())["cases"][: args.limit]
    config = load_retrieval_config(Path("configs/retrieval.yaml"))
    terms = CuratedTerminology(Path("configs/terminology_demo.yaml"))
    dense = DenseRetriever.from_artifacts(args.chunks, args.embeddings, config.dense)
    bm25 = BM25Retriever(dense.chunks, config.bm25)
    hybrid = HybridRetriever(bm25, dense, **config.hybrid.model_dump())
    retrievers = dict(bm25=bm25, dense=dense, hybrid=hybrid)
    generator = VoyagerGroundedGenerator()
    corpus_hash = fingerprint([c.model_dump(mode="json") for c in dense.chunks])
    configs = {
        name: {
            **{k: generator.metadata[k] for k in ("model", "temperature", "max_tokens")},
            "kind": name,
            "corpus_sha256": corpus_hash if name != "base_llm" else None,
            "top_k": 5,
            "graph": args.with_graph if name == "trustmed" else False,
            "retrieval": config.model_dump() if name != "base_llm" else None,
        }
        for name in args.systems
    }
    from trustmed.evaluation.provenance import file_sha256, runtime_versions

    inputs = [
        args.cases,
        args.chunks,
        args.embeddings / "manifest.json",
        args.calibration,
        Path("configs/retrieval.yaml"),
        Path("configs/terminology_demo.yaml"),
        Path("src/trustmed/evaluation/final_adapters.py"),
        Path("src/trustmed/orchestration/finalization.py"),
        Path("src/trustmed/orchestration/grounding.py"),
        Path("src/trustmed/orchestration/pipeline.py"),
    ]
    provenance = {
        "files": {str(path): file_sha256(path) for path in inputs},
        "runtime": runtime_versions(),
    }
    args.output.mkdir(parents=True)
    (args.output / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n")
    write_records(questions, args.output / "questions.jsonl")
    (args.output / "configs.json").write_text(json.dumps(configs, indent=2) + "\n")
    predictions = []
    with ExitStack() as resources:
        session = resources.enter_context(session_factory()())
        if args.with_graph:
            from trustmed.knowledge_graph.neo4j_projection import connect, database
            from trustmed.retrieval.graph import GraphRetriever

            try:
                driver = resources.enter_context(connect())
                driver.verify_connectivity()
            except Exception as exc:
                graph_status = type(exc).__name__
            else:
                aliases = {}
                for (_, alias), (system, candidate) in terms.concepts.items():
                    aliases.setdefault((system, str(candidate["id"])), []).append(alias)
                retrievers["graph"] = GraphRetriever(driver, database(), session, aliases)
                graph_status = "HEALTHY"
            configs.get("trustmed", {})["graph_available"] = graph_status == "HEALTHY"
            configs.get("trustmed", {})["graph_status"] = graph_status
            (args.output / "configs.json").write_text(json.dumps(configs, indent=2) + "\n")
        pipeline = build_pipeline(
            terms,
            retrievers,
            generator=generator,
            verifier=generator.verify,
            provenance=postgres_provenance(session),
            calibration=Calibration.load(args.calibration),
            **config.hybrid.model_dump(),
        )
        adapters = {
            "trustmed": lambda request: pipeline_prediction(
                pipeline.invoke({"user_query": request["question"], "mode": "fused", "top_k": 5})
            ),
            "baseline_rag": GenerationBaseline(generator, hybrid),
            "base_llm": GenerationBaseline(generator),
        }
        # Warm the fixed encoder once, separately from per-response timing.
        warm_started = perf_counter()
        try:
            dense.search("embedding warmup", top_k=1)
        except Exception:
            # Capture actual retrieval failures per question; base LLM can still run.
            pass
        warmup_seconds = perf_counter() - warm_started
        for question in questions:
            for name in args.systems:
                row = capture(adapters[name], question, name)
                predictions.append(row)
                with (args.output / "predictions.jsonl").open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(row, allow_nan=False) + "\n")
                print(
                    json.dumps(
                        {
                            "system": name,
                            "question_id": question["id"],
                            "error": row.get("error"),
                            "latency_ms": row["latency_ms"],
                        }
                    ),
                    flush=True,
                )
    report = build_report(questions, predictions, args.systems, configs)
    report["warmup_seconds"] = warmup_seconds
    report["run_configs"] = configs
    report["provenance"] = provenance
    (args.output / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
