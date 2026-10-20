"""Run after installing the project in editable mode."""

import argparse
import logging
from pathlib import Path

import yaml

from trustmed.config import load_sources
from trustmed.ingestion.base import write_jsonl
from trustmed.ingestion.medlineplus import ingest
from trustmed.logging import configure_logging


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest a small configured MedlinePlus URL batch")
    parser.add_argument("--config", type=Path, default=Path("configs/sources.yaml"))
    parser.add_argument("--output", type=Path, default=Path("data/raw/medlineplus_documents.jsonl"))
    parser.add_argument("--limit", type=int)
    parser.add_argument("--timeout", type=float)
    args = parser.parse_args()
    configure_logging()
    try:
        config = load_sources(args.config)
        if args.timeout is not None:
            config = type(config).model_validate({**config.model_dump(), "timeout": args.timeout})
        if args.limit is not None and args.limit < 1:
            parser.error("--limit must be positive")
        if not config.enabled or not config.urls:
            logging.info("No enabled URLs configured; output was not written")
            return
        count = write_jsonl(ingest(config, args.limit), args.output)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        parser.error(str(exc))
    logging.info("Wrote %d documents to %s", count, args.output)


if __name__ == "__main__":
    main()
