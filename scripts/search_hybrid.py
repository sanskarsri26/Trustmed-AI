"""Search Chunk JSONL using independent BM25/dense reciprocal-rank fusion."""

import argparse
import sys
from pathlib import Path

import yaml

from trustmed.jsonl import read_jsonl
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.config import load_retrieval_config
from trustmed.retrieval.dense import DenseRetriever
from trustmed.retrieval.hybrid import HybridRetriever
from trustmed.schemas import Chunk


def main() -> None:
    sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chunks", type=Path, default=Path("data/chunks/medlineplus_chunks.jsonl"))
    parser.add_argument("--config", type=Path, default=Path("configs/retrieval.yaml"))
    parser.add_argument("--embeddings", type=Path, help="Verified corpus embedding directory")
    parser.add_argument("--query", required=True)
    parser.add_argument("--top-k", type=int)
    args = parser.parse_args()
    if args.top_k is not None and args.top_k < 1:
        parser.error("--top-k must be positive")
    try:
        config = load_retrieval_config(args.config)
        if args.embeddings:
            dense = DenseRetriever.from_artifacts(args.chunks, args.embeddings, config.dense)
        else:
            dense = DenseRetriever(list(read_jsonl(args.chunks, Chunk)), config.dense)
        retriever = HybridRetriever(
            BM25Retriever(dense.chunks, config.bm25),
            dense,
            **config.hybrid.model_dump(),
        )
        results = retriever.search(args.query, args.top_k or 5)
    except (
        OSError,
        ValueError,
        RuntimeError,
        ImportError,
        KeyError,
        TypeError,
        yaml.YAMLError,
    ) as exc:
        parser.error(str(exc))
    print(f"Query: {args.query}\n")
    if not results:
        print("No results (empty query or corpus).")
    for result in results:
        print(
            f"   BM25 rank={result.metadata['bm25_rank']}; "
            f"Dense rank={result.metadata['dense_rank']}"
        )
        evidence = result.evidence
        print(f"{result.rank}. score={result.score:.4f}")
        print(f"   source={evidence.source_name}")
        print(f"   title={evidence.title}")
        section = str(result.metadata.get("section_title"))
        print(f"   section={section[:160]}{'...' if len(section) > 160 else ''}")
        print(f"   chunk_id={result.chunk_id}")
        suffix = "..." if len(evidence.passage_text) > 240 else ""
        print(f"   text={evidence.passage_text[:240]}{suffix}")


if __name__ == "__main__":
    main()
