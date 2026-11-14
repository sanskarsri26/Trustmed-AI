"""Score frozen validation/test retrieval on both snapshots without retuning the system."""

import argparse
import json
from contextlib import ExitStack
from pathlib import Path

from scripts.run_retrieval_benchmark import GraphAugmented
from scripts.run_validation_benchmark import validate_snapshot, verify_review
from trustmed.evaluation.benchmark_agent import (
    EvaluationAgent,
    retrieval_adapter,
    run_system,
    write_records,
)
from trustmed.evaluation.provenance import file_sha256, runtime_versions
from trustmed.evaluation.releases import select_for_scoring, verify_release
from trustmed.jsonl import read_jsonl
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.config import load_retrieval_config
from trustmed.retrieval.dense import DenseRetriever
from trustmed.retrieval.hybrid import HybridRetriever
from trustmed.schemas import Chunk, Document


def check_protocol(path):
    protocol = json.loads(path.read_text())
    for name, expected in protocol["files"].items():
        if file_sha256(Path(name)) != expected:
            raise ValueError(f"Frozen research input changed: {name}")
    return protocol


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--protocol", type=Path, default=Path("configs/research_evaluation_protocol.json")
    )
    parser.add_argument("--bundle", type=Path, default=Path("TrustMedAI-Sanskar-Handoff"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Use a fresh output directory")
    protocol = check_protocol(args.protocol)
    release = Path("data/eval/releases/v2")
    manifest, all_rows = verify_release(release)
    if manifest["sha256"] != protocol["release_sha256"]:
        parser.error("Frozen release fingerprint changed")
    selected = [q for split in ("validation", "test") for q in select_for_scoring(all_rows, split)]
    config = load_retrieval_config(Path("configs/retrieval.yaml"))
    from trustmed.db.session import session_factory
    from trustmed.knowledge_graph.neo4j_projection import connect, database
    from trustmed.retrieval.graph import GraphRetriever
    from trustmed.terminology.curated import CuratedTerminology

    terms = CuratedTerminology(Path("configs/terminology_demo.yaml"))
    aliases = {}
    for (_, alias), (system, candidate) in terms.concepts.items():
        aliases.setdefault((system, str(candidate["id"])), []).append(alias)
    args.output.mkdir(parents=True)
    predictions = []
    questions = [q.benchmark_record() for q in selected]
    write_records(questions, args.output / "questions.jsonl")
    with ExitStack() as resources:
        driver = resources.enter_context(connect())
        driver.verify_connectivity()  # explicit graph comparison requires a healthy graph
        session = resources.enter_context(session_factory()())
        graph = GraphRetriever(driver, database(), session, aliases)
        for version, corpus_path, embedding_path in (
            (
                "original13",
                args.bundle / "evaluation/baseline/corpus",
                args.bundle / "evaluation/baseline/embeddings",
            ),
            (
                "expanded59",
                args.bundle / "corpus/authoritative-v2-next",
                args.bundle / "embeddings/authoritative-v2-next",
            ),
        ):
            documents = list(read_jsonl(corpus_path / "documents.jsonl", Document))
            chunks = list(read_jsonl(corpus_path / "chunks.jsonl", Chunk))
            if version == "original13":
                validate_snapshot(selected, documents, chunks)
                verify_review(
                    release,
                    manifest,
                    selected,
                    corpus_path / "documents.jsonl",
                    corpus_path / "chunks.jsonl",
                )
            bm25 = BM25Retriever(chunks, config.bm25)
            dense = DenseRetriever.from_artifacts(
                corpus_path / "chunks.jsonl", embedding_path, config.dense
            )
            dense.search("embedding warmup", top_k=1)
            retrievers = {
                "bm25": bm25,
                "dense": dense,
                "hybrid": HybridRetriever(bm25, dense, **config.hybrid.model_dump()),
                "graph_augmented": GraphAugmented(
                    bm25, dense, graph, config.hybrid, {c.chunk_id for c in chunks}
                ),
            }
            corpus = [d.model_dump(mode="json") for d in documents]
            version_rows = []
            for name, retriever in retrievers.items():
                rows = run_system(
                    questions,
                    retrieval_adapter(retriever, max_chunks=5, evidence_limit=5),
                    f"{version}/{name}",
                    {
                        "protocol": file_sha256(args.protocol),
                        "top_k_chunks": 5,
                        **config.model_dump(),
                    },
                    corpus,
                )
                predictions.extend(rows)
                version_rows.extend(rows)
            if version == "original13":
                report = EvaluationAgent(
                    (1, 3, 5), protocol["seed"], protocol["bootstrap_samples"]
                ).evaluate(questions, version_rows, corpus)
                report["judgment_provenance"] = (
                    "Frozen v2 single AI source review, exact 13-document snapshot"
                )
                report["ranking_unit"] = (
                    "Unique documents within five retrieved chunks; MRR is observed at this depth."
                )
                (args.output / "legacy_document_report.json").write_text(
                    json.dumps(report, indent=2) + "\n"
                )
            print(
                json.dumps(
                    {
                        "corpus": version,
                        "questions": len(questions),
                        "outputs": len(version_rows),
                        "failures": sum(bool(r.get("error")) for r in version_rows),
                    }
                ),
                flush=True,
            )
    write_records(predictions, args.output / "predictions.jsonl")
    (args.output / "manifest.json").write_text(
        json.dumps(
            {
                "protocol": file_sha256(args.protocol),
                "release": manifest["sha256"],
                "runtime": runtime_versions(),
                "prediction_rows": len(predictions),
                "scope": (
                    "Legacy judgments score only original13. "
                    "Expanded59 awaits pooled passage judgments."
                ),
            },
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
