"""Chunk local Document JSONL into provenance-preserving Chunk JSONL."""

import argparse
from itertools import islice
from pathlib import Path
from statistics import mean

import yaml

from trustmed.jsonl import read_jsonl, write_jsonl
from trustmed.preprocessing.chunking import chunk_document
from trustmed.retrieval.config import load_retrieval_config
from trustmed.schemas import Document


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/raw/medlineplus_documents.jsonl"))
    parser.add_argument("--output", type=Path, default=Path("data/chunks/medlineplus_chunks.jsonl"))
    parser.add_argument("--config", type=Path, default=Path("configs/retrieval.yaml"))
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    if args.input.resolve() == args.output.resolve():
        parser.error("Input and output must be different files")
    try:
        config = load_retrieval_config(args.config)
        documents = list(islice(read_jsonl(args.input, Document), args.limit))
        if len({d.document_id for d in documents}) != len(documents):
            raise ValueError("Duplicate document IDs in input")
        chunks = [chunk for doc in documents for chunk in chunk_document(doc, config.chunking)]
        write_jsonl(chunks, args.output)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        parser.error(str(exc))
    counts = [chunk.metadata["word_count"] for chunk in chunks]
    print(f"Documents processed: {len(documents)}")
    print(f"Chunks generated: {len(chunks)}")
    print(f"Average chunk words: {mean(counts) if counts else 0:.2f}")
    print(f"Minimum chunk words: {min(counts, default=0)}")
    print(f"Maximum chunk words: {max(counts, default=0)}")


if __name__ == "__main__":
    main()
