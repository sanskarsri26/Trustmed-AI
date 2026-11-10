"""Shared local artifact arguments for import and parity."""

import argparse
from pathlib import Path


def parser_for_import(description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--release-id", default="expanded-841469")
    parser.add_argument("--sol-job-id")
    for name, path in {
        "raw": "data/raw/expanded_documents.jsonl",
        "documents": "data/cleaned/expanded_documents.jsonl",
        "chunks": "data/chunks/expanded_chunks.jsonl",
        "manifest": "data/manifests/corpus_manifest.jsonl",
        "summary": "data/manifests/corpus_manifest.summary.json",
        "preflight": "data/manifests/evaluation_preflight.json",
        "evaluation": "data/eval/releases/v1",
        "embeddings": "data/embeddings/expanded-psavjani-841469",
        "config": "configs/retrieval.yaml",
    }.items():
        parser.add_argument("--" + name, type=Path, default=Path(path))
    parser.add_argument("--dry-run", action="store_true", help="Validate inputs without a database")
    return parser
