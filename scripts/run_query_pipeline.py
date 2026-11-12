"""Inspect query routing, cited retrieval evidence, and specialist responses."""

import argparse
from contextlib import ExitStack
from pathlib import Path

from trustmed.orchestration.pipeline import PipelineState, build_pipeline
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.config import load_retrieval_config
from trustmed.retrieval.dense import DenseRetriever
from trustmed.retrieval.hybrid import HybridRetriever
from trustmed.terminology.curated import CuratedTerminology


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", required=True)
    parser.add_argument("--chunks", type=Path, required=True)
    parser.add_argument("--embeddings", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=Path("configs/retrieval.yaml"))
    parser.add_argument("--mapping", type=Path, default=Path("configs/terminology_demo.yaml"))
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument(
        "--mode", choices=("auto", "bm25", "dense", "hybrid", "graph", "fused"), default="auto"
    )
    parser.add_argument("--with-graph", action="store_true")
    args = parser.parse_args()
    if args.top_k < 1 or not args.query.strip():
        parser.error("Supply a nonempty query and positive --top-k")
    config = load_retrieval_config(args.config)
    terminology = CuratedTerminology(args.mapping)
    dense = DenseRetriever.from_artifacts(args.chunks, args.embeddings, config.dense)
    bm25 = BM25Retriever(dense.chunks, config.bm25)
    hybrid = HybridRetriever(bm25, dense, **config.hybrid.model_dump())
    retrievers = {"bm25": bm25, "dense": dense, "hybrid": hybrid}
    with ExitStack() as stack:
        if args.with_graph or args.mode == "graph":
            from trustmed.db.session import session_factory
            from trustmed.knowledge_graph.neo4j_projection import connect, database
            from trustmed.retrieval.graph import GraphRetriever

            aliases = {}
            for (_, alias), (system, candidate) in terminology.concepts.items():
                aliases.setdefault((system, str(candidate["id"])), []).append(alias)
            driver = stack.enter_context(connect())
            session = stack.enter_context(session_factory()())
            retrievers["graph"] = GraphRetriever(driver, database(), session, aliases)
        pipeline = build_pipeline(terminology, retrievers, **config.hybrid.model_dump())
        result = pipeline.invoke({"user_query": args.query, "mode": args.mode, "top_k": args.top_k})
        print(PipelineState.model_validate(result).model_dump_json(indent=2, exclude_none=True))


if __name__ == "__main__":
    main()
