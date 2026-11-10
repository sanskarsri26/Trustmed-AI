"""Clean local Document JSONL while preserving raw identity and source provenance."""

import argparse
from pathlib import Path

import yaml

from trustmed.jsonl import read_jsonl, write_jsonl
from trustmed.preprocessing.text_cleanup import clean_document
from trustmed.retrieval.config import load_retrieval_config
from trustmed.schemas import Document


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/raw/medlineplus_documents.jsonl"))
    parser.add_argument(
        "--output", type=Path, default=Path("data/cleaned/medlineplus_documents.jsonl")
    )
    parser.add_argument("--config", type=Path, default=Path("configs/retrieval.yaml"))
    args = parser.parse_args()
    if args.input.resolve() == args.output.resolve():
        parser.error("Input and output must be different files; preserve the raw corpus")
    try:
        config = load_retrieval_config(args.config)
        documents = list(read_jsonl(args.input, Document))
        cleaned = [clean_document(doc, config.cleanup) for doc in documents]
        write_jsonl(cleaned, args.output)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        parser.error(str(exc))
    changed = sum(a.raw_text != b.raw_text for a, b in zip(documents, cleaned))
    print(f"Documents processed: {len(documents)}")
    print(f"Documents changed: {changed}")
    print(f"Original words: {sum(len(d.raw_text.split()) for d in documents)}")
    print(f"Cleaned words: {sum(len(d.raw_text.split()) for d in cleaned)}")


if __name__ == "__main__":
    main()
