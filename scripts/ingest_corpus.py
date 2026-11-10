"""Fetch only the configured corpus records and write a provenance ledger."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from trustmed.ingestion.base import write_jsonl
from trustmed.ingestion.corpus import ingest_corpus, load_manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/corpus.yaml"))
    parser.add_argument("--output", type=Path, default=Path("data/raw/expanded_documents.jsonl"))
    parser.add_argument("--ledger", type=Path, default=Path("data/manifests/corpus_manifest.jsonl"))
    args = parser.parse_args()
    summary = args.ledger.with_suffix(".summary.json")
    paths = [args.config, args.output, args.ledger, summary]
    if len({p.resolve() for p in paths}) != len(paths) or any(p.exists() for p in paths[1:]):
        parser.error("Choose fresh, distinct output paths")
    docs, rows = ingest_corpus(load_manifest(args.config))
    write_jsonl(docs, args.output)
    args.ledger.parent.mkdir(parents=True, exist_ok=True)
    args.ledger.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    stats = {
        "config_sha256": hashlib.sha256(args.config.read_bytes()).hexdigest(),
        "documents_sha256": hashlib.sha256(args.output.read_bytes()).hexdigest(),
        "documents_by_source": dict(Counter(d.source_name for d in docs)),
        "documents_by_source_type": dict(Counter(d.source_type.value for d in docs)),
        "total_words": sum(len(d.raw_text.split()) for d in docs),
        "statuses": dict(Counter(r["status"] for r in rows)),
        "duplicate_count": sum(r["status"] == "duplicate" for r in rows),
        "failed_count": sum(r["status"] == "failed" for r in rows),
    }
    summary.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(stats, indent=2))
    return int(bool(stats["failed_count"]) or not docs)


if __name__ == "__main__":
    raise SystemExit(main())
