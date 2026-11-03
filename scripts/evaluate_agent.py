"""Import held-out benchmarks or score saved predictions without network or model calls."""

import argparse
import json
from pathlib import Path

from trustmed.evaluation.benchmark_agent import (
    EvaluationAgent,
    import_benchmark,
    read_records,
    retrieval_adapter,
    run_system,
    write_records,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    convert = commands.add_parser("import")
    convert.add_argument("--input", type=Path, required=True)
    convert.add_argument(
        "--dataset",
        choices=["healthsearchqa", "pubmedqa", "medqa", "medmcqa", "curated"],
        required=True,
    )
    convert.add_argument(
        "--format", choices=["jsonl", "json", "pubmedqa-original"], default="jsonl"
    )
    convert.add_argument("--split", required=True)
    convert.add_argument("--source", required=True, help="Original release URL and pinned version")
    convert.add_argument("--limit", type=int)
    convert.add_argument("--seed", type=int, default=573)
    convert.add_argument("--output", type=Path, required=True)
    retrieve = commands.add_parser("retrieve")
    retrieve.add_argument("--questions", type=Path, required=True)
    retrieve.add_argument("--chunks", type=Path, required=True)
    retrieve.add_argument("--corpus", type=Path, required=True)
    retrieve.add_argument("--retriever", choices=["bm25", "dense", "hybrid"], required=True)
    retrieve.add_argument("--config", type=Path, default=Path("configs/retrieval.yaml"))
    retrieve.add_argument("--output", type=Path, required=True)
    score = commands.add_parser("score")
    score.add_argument("--questions", type=Path, required=True)
    score.add_argument("--predictions", type=Path, required=True)
    score.add_argument(
        "--corpus", type=Path, help="Optional original corpus JSONL for leakage checks"
    )
    score.add_argument("--ks", type=int, nargs="+", default=[1, 3, 5])
    score.add_argument("--bootstrap-samples", type=int, default=1000)
    score.add_argument("--seed", type=int, default=573)
    score.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "import":
        inputs = [args.input]
    elif args.command == "retrieve":
        inputs = [args.questions, args.chunks, args.corpus, args.config]
    else:
        inputs = [args.questions, args.predictions, args.corpus]
    if args.output.resolve() in {p.resolve() for p in inputs if p is not None}:
        parser.error("output must not overwrite an input")
    if args.output.exists():
        parser.error("output already exists; choose a new report path")
    try:
        if args.command == "import":
            if args.format == "jsonl":
                raw = read_records(args.input)
            else:
                raw = json.loads(args.input.read_text(encoding="utf-8"))
                if args.format == "pubmedqa-original":
                    if not isinstance(raw, dict):
                        raise ValueError("original PubMedQA input must be a PMID-keyed object")
                    raw = list(raw.values())
                if not isinstance(raw, list) or not all(isinstance(r, dict) for r in raw):
                    raise ValueError("input must contain a list of question objects")
            rows = import_benchmark(
                raw, args.dataset, args.split, args.source, limit=args.limit, seed=args.seed
            )
            write_records(rows, args.output)
            print(f"Imported {len(rows)} questions. No system benchmark has been run.")
        elif args.command == "retrieve":
            from trustmed.jsonl import read_jsonl
            from trustmed.retrieval.bm25 import BM25Retriever
            from trustmed.retrieval.config import load_retrieval_config
            from trustmed.schemas import Chunk

            config = load_retrieval_config(args.config)
            chunks = list(read_jsonl(args.chunks, Chunk))
            if args.retriever == "bm25":
                retriever = BM25Retriever(chunks, config.bm25)
                settings = config.bm25.model_dump()
            else:
                from trustmed.retrieval.dense import DenseRetriever

                retriever = DenseRetriever(chunks, config.dense)
                # Exclude one-time model loading and corpus encoding from per-query timing.
                retriever.build_index()
                settings = {**config.dense.model_dump(), "model_info": retriever.model_info}
                if args.retriever == "hybrid":
                    from trustmed.retrieval.hybrid import HybridRetriever

                    retriever = HybridRetriever(
                        BM25Retriever(chunks, config.bm25), retriever, **config.hybrid.model_dump()
                    )
                    settings["hybrid"] = config.hybrid.model_dump()
            rows = run_system(
                read_records(args.questions),
                retrieval_adapter(retriever),
                args.retriever + "_retrieval",
                settings,
                read_records(args.corpus),
            )
            from trustmed.evaluation.benchmark_agent import check_leakage

            print(
                "Leakage:",
                check_leakage(read_records(args.questions), read_records(args.corpus))["counts"],
            )
            write_records(rows, args.output)
            print(f"Saved {len(rows)} retrieval outputs. No medical answers were generated.")
        else:
            report = EvaluationAgent(tuple(args.ks), args.seed, args.bootstrap_samples).evaluate(
                read_records(args.questions),
                read_records(args.predictions),
                read_records(args.corpus) if args.corpus else None,
            )
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(
                json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
            )
            print("Leakage:", report["leakage_check"].get("counts", "not checked"))
            print(f"Scored {len(report['per_question'])} system/question records.")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
