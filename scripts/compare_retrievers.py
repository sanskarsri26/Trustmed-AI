"""Real-model BM25/dense evaluation on one fixed corpus and question set."""

import argparse
import hashlib
import json
import platform
import sys
from importlib.metadata import version
from pathlib import Path

import yaml

from trustmed.evaluation.retrieval_comparison import compare_retrievers, preview
from trustmed.evaluation.retrieval_metrics import RetrievalQuestion
from trustmed.jsonl import read_jsonl
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.config import load_retrieval_config
from trustmed.retrieval.dense import DenseRetriever
from trustmed.schemas import Chunk


def main() -> None:
    sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chunks", type=Path, default=Path("data/chunks/medlineplus_chunks.jsonl"))
    parser.add_argument(
        "--questions", type=Path, default=Path("data/eval/dev_retrieval_questions.jsonl")
    )
    parser.add_argument("--config", type=Path, default=Path("configs/retrieval.yaml"))
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--output", type=Path, help="Optional development JSON diagnostics report")
    parser.add_argument(
        "--inspect-query",
        action="append",
        default=[],
        help="Additional manual query, outside the scored question set; repeatable",
    )
    args = parser.parse_args()
    if args.top_k < 1:
        parser.error("--top-k must be positive")
    if args.output and args.output.resolve() in {
        args.chunks.resolve(),
        args.questions.resolve(),
        args.config.resolve(),
    }:
        parser.error("Report output must not overwrite chunks, questions, or configuration")
    try:
        config = load_retrieval_config(args.config)
        ks = sorted(set([k for k in config.evaluation.ks if k <= args.top_k] + [args.top_k]))
        chunks = list(read_jsonl(args.chunks, Chunk))
        questions = list(read_jsonl(args.questions, RetrievalQuestion))
        bm25 = BM25Retriever(chunks, config.bm25)
        dense = DenseRetriever(chunks, config.dense)
        report = compare_retrievers(bm25, dense, questions, ks)
        report["run"] = {
            "chunks_sha256": hashlib.sha256(args.chunks.read_bytes()).hexdigest(),
            "questions_sha256": hashlib.sha256(args.questions.read_bytes()).hexdigest(),
            "chunk_count": len(chunks),
            "configuration": config.model_dump(),
            "model_info": dense.model_info,
            "python": platform.python_version(),
            "packages": {
                name: version(name)
                for name in ("sentence-transformers", "torch", "numpy", "transformers")
            },
            "metric_convention": "unique document titles; full-ranking MRR; chunk top3 previews",
        }
        report["inspection_queries"] = [
            {
                "query": query,
                "bm25_top3": preview(bm25.search(query, top_k=3)),
                "dense_top3": preview(dense.search(query, top_k=3)),
            }
            for query in args.inspect_query
        ]
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(
                json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
    except (OSError, ValueError, RuntimeError, ImportError, yaml.YAMLError) as exc:
        parser.error(str(exc))
    print(f"Retrieval comparison: {len(questions)} questions; unique-document metrics")
    print(f"{'Metric':<16} {'BM25':>8} {'Dense':>8}")
    for metric in report["bm25"]:
        print(f"{metric:<16} {report['bm25'][metric]:>8.4f} {report['dense'][metric]:>8.4f}")
    print("\nFirst relevant ranks use unique document titles; None means no hit.")
    for row in report["per_query"]:
        print(f"\n{row['id']}: {row['question']}")
        print(f"Expected: {', '.join(row['expected_titles'])}")
        print(f"BM25: rank={row['bm25_first_relevant_rank']}; top={row['bm25_top_result']}")
        print(f"Dense: rank={row['dense_first_relevant_rank']}; top={row['dense_top_result']}")
        print(f"Winner: {row['winner']}")
    print(f"\nWinner counts: {report['winner_counts']}")
    for row in report["inspection_queries"]:
        print(f"\nManual query (not scored): {row['query']}")
        for key in ("bm25_top3", "dense_top3"):
            print(key + ":")
            for rank, result in enumerate(row[key], 1):
                print(f"  {rank}. {result['title']} | {result['section']}")


if __name__ == "__main__":
    main()
