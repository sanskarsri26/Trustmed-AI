"""Import bounded discussion exports into the isolated PostgreSQL corpus."""

import argparse
import json
from pathlib import Path

from trustmed.db.experience import ExperienceRepository
from trustmed.db.session import session_factory
from trustmed.ingestion.experience import (
    DiscussionPage,
    ExperienceImportConfig,
    normalize_experiences,
)
from trustmed.jsonl import read_jsonl, write_jsonl


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Local discussion pages JSONL")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--config", type=Path, help="Optional JSON import settings")
    parser.add_argument("--persist", action="store_true")
    args = parser.parse_args()
    config = (
        ExperienceImportConfig.model_validate_json(args.config.read_text(encoding="utf-8"))
        if args.config
        else None
    )
    documents, chunks, counts = normalize_experiences(
        read_jsonl(args.input, DiscussionPage), config
    )
    args.output.mkdir(parents=True, exist_ok=False)
    write_jsonl(documents, args.output / "documents.jsonl")
    write_jsonl(chunks, args.output / "chunks.jsonl")
    if args.persist:
        with session_factory().begin() as session:
            ExperienceRepository(session).import_snapshot(documents, chunks)
    print(json.dumps({**counts, "documents": len(documents), "chunks": len(chunks)}))


if __name__ == "__main__":
    main()
