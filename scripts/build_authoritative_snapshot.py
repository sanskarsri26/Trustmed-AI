"""List bounded authoritative candidates or build a new corpus version."""

import argparse
import json
from pathlib import Path

from trustmed.ingestion.corpus import load_manifest
from trustmed.ingestion.snapshot import build_snapshot, discover, validate_snapshot
from trustmed.jsonl import read_jsonl
from trustmed.retrieval.config import load_retrieval_config
from trustmed.schemas import Document


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--retrieval-config", default="configs/retrieval.yaml")
    parser.add_argument("--max-documents", type=int, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--previous-documents", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    config = load_manifest(args.config)
    if args.dry_run:
        print(
            json.dumps(
                [entry.model_dump(mode="json") for entry in discover(config, args.max_documents)],
                indent=2,
            )
        )
        return
    if args.output is None:
        parser.error("--output is required for collection")
    previous = (
        list(read_jsonl(args.previous_documents, Document)) if args.previous_documents else []
    )
    chunking = load_retrieval_config(args.retrieval_config).chunking
    build_snapshot(config, chunking, args.max_documents, args.output, previous)
    print(json.dumps(validate_snapshot(args.output), indent=2))


if __name__ == "__main__":
    main()
