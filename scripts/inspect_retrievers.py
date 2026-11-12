"""Inspect independent retrieval rankings for a single query."""

import argparse
import json
from pathlib import Path

from scripts.search_graph import graph_search
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.config import load_retrieval_config
from trustmed.retrieval.dense import DenseRetriever
from trustmed.retrieval.hybrid import HybridRetriever


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", required=True)
    parser.add_argument("--chunks", type=Path, required=True)
    parser.add_argument("--embeddings", type=Path, required=True)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--config", type=Path, default=Path("configs/retrieval.yaml"))
    parser.add_argument("--mapping", type=Path, default=Path("configs/terminology_demo.yaml"))
    args = parser.parse_args()
    if args.top_k <= 0:
        parser.error("--top-k must be positive")
    config = load_retrieval_config(args.config)
    dense = DenseRetriever.from_artifacts(args.chunks, args.embeddings, config.dense)
    bm25 = BM25Retriever(dense.chunks, config.bm25)
    hybrid = HybridRetriever(bm25, dense, **config.hybrid.model_dump())
    report = {
        name: [row.model_dump(mode="json") for row in retriever.search(args.query, args.top_k)]
        for name, retriever in (("bm25", bm25), ("dense", dense), ("hybrid", hybrid))
    }
    report["graph"] = graph_search(args.query, args.top_k, args.mapping)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
