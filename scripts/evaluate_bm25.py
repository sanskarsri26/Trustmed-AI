"""Evaluate a fixed development set using deduplicated document rankings."""

import argparse
from pathlib import Path

import yaml

from trustmed.evaluation.retrieval_metrics import (
    RetrievalQuestion,
    evaluate,
    recall_at_k,
)
from trustmed.jsonl import read_jsonl
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.config import load_retrieval_config
from trustmed.schemas import Chunk


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chunks", type=Path, default=Path("data/chunks/medlineplus_chunks.jsonl"))
    parser.add_argument(
        "--questions", type=Path, default=Path("data/eval/dev_retrieval_questions.jsonl")
    )
    parser.add_argument("--config", type=Path, default=Path("configs/retrieval.yaml"))
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--show-failures", action="store_true")
    args = parser.parse_args()
    if args.top_k < 1:
        parser.error("--top-k must be positive")
    try:
        config = load_retrieval_config(args.config)
        ks = sorted(set([k for k in config.evaluation.ks if k <= args.top_k] + [args.top_k]))
        retriever = BM25Retriever(list(read_jsonl(args.chunks, Chunk)), config.bm25)
        questions = list(read_jsonl(args.questions, RetrievalQuestion))
        metrics = evaluate(retriever, questions, ks)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        parser.error(str(exc))
    print("BM25 Retrieval Evaluation (unique document titles)")
    print(f"Questions: {len(questions)}")
    for key, value in metrics.items():
        print(f"{key}: {value:.4f}")
    print("MRR uses the full document ranking; section hints are not scored.")
    if args.show_failures:
        for question in questions:
            results = retriever.search(question.question, top_k=max(1, len(retriever.chunks)))
            if recall_at_k(results, question.relevant_document_titles, args.top_k) == 0:
                print(f"FAILED: {question.id} {question.question}")
                print(f"Expected: {', '.join(question.relevant_document_titles)}")
                title = results[0].evidence.title if results else "(no matches)"
                print(f"Top result: {title}")


if __name__ == "__main__":
    main()
