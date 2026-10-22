"""Validate chunks and build an ephemeral BM25 index; no index artifact is saved."""

import argparse
from pathlib import Path

import yaml

from trustmed.jsonl import read_jsonl
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.config import load_retrieval_config
from trustmed.schemas import Chunk


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chunks", type=Path, default=Path("data/chunks/medlineplus_chunks.jsonl"))
    parser.add_argument("--config", type=Path, default=Path("configs/retrieval.yaml"))
    args = parser.parse_args()
    try:
        config = load_retrieval_config(args.config)
        retriever = BM25Retriever(list(read_jsonl(args.chunks, Chunk)), config.bm25)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        parser.error(str(exc))
    print(f"Indexed chunks: {len(retriever.chunks)}")
    print(f"Vocabulary size: {len(retriever.document_frequency)}")
    print("Index built in memory only; search rebuilds it at startup.")


if __name__ == "__main__":
    main()
