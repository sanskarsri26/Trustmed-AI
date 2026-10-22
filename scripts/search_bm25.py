"""Search a tiny local chunk corpus, rebuilding BM25 in memory at startup."""

import argparse
import sys
from pathlib import Path

import yaml

from trustmed.jsonl import read_jsonl
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.config import load_retrieval_config
from trustmed.schemas import Chunk


def main() -> None:
    # Legacy Windows pipes may use cp1252; escape unsupported preview characters.
    sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chunks", type=Path, default=Path("data/chunks/medlineplus_chunks.jsonl"))
    parser.add_argument("--config", type=Path, default=Path("configs/retrieval.yaml"))
    parser.add_argument("--query", required=True)
    parser.add_argument("--top-k", type=int)
    args = parser.parse_args()
    try:
        config = load_retrieval_config(args.config)
        retriever = BM25Retriever(list(read_jsonl(args.chunks, Chunk)), config.bm25)
        results = retriever.search(args.query, args.top_k)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        parser.error(str(exc))
    print(f"Query: {args.query}\n")
    if not results:
        print("No lexical matches.")
    for result in results:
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
