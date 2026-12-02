"""Measure local scoped retrieval on the real experience release; no generator or HTTP client."""

import argparse
import json
from contextlib import nullcontext
from pathlib import Path
from time import perf_counter

from scripts.profile_browser_chat import QUESTIONS
from trustmed.db.session import session_factory
from trustmed.knowledge_graph.neo4j_projection import connect, database
from trustmed.latency import capture, lane
from trustmed.orchestration.pipeline import build_pipeline
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.config import load_retrieval_config
from trustmed.retrieval.dense import DenseRetriever, share_query_encoding
from trustmed.retrieval.experience_release import load_minimized_experiences
from trustmed.retrieval.graph import GraphRetriever
from trustmed.retrieval.hybrid import HybridRetriever
from trustmed.terminology.curated import CuratedTerminology


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--compare-encoding",
        action="store_true",
        help="Pair each query with a second search that encodes both lanes separately",
    )
    for name in ("chunks", "embeddings", "experience-chunks", "experience-embeddings"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    config = load_retrieval_config(Path("configs/retrieval.yaml"))
    terms = CuratedTerminology(Path("configs/terminology_demo.yaml"))
    exp, release = load_minimized_experiences(
        config, args.experience_chunks, args.experience_embeddings
    )
    dense = DenseRetriever.from_artifacts(args.chunks, args.embeddings, config.dense)
    bm25 = BM25Retriever(dense.chunks, config.bm25)
    aliases = {}
    for (_, alias), (system, candidate) in terms.concepts.items():
        aliases.setdefault((system, str(candidate["id"])), []).append(alias)

    class ExperienceLane:
        def search(self, query, **kwargs):
            with lane("experience"):
                exp.dense.encoder = dense.encoder
                return exp.search(query, **kwargs)

    print(json.dumps({"release": release}), flush=True)
    with connect() as driver, session_factory()() as session:
        pipeline = build_pipeline(
            terms,
            {
                "bm25": bm25,
                "dense": dense,
                "hybrid": HybridRetriever(bm25, dense, **config.hybrid.model_dump()),
                "graph": GraphRetriever(driver, database(), session, aliases),
            },
            experience_retriever=ExperienceLane(),
            **config.hybrid.model_dump(),
        )
        for rep in range(4):
            for question in (6, 7):
                arms = [True]
                if args.compare_encoding:
                    arms = [False, True] if (rep + question) % 2 else [True, False]
                reference = None
                for shared in arms:
                    with capture() as profile, share_query_encoding() if shared else nullcontext():
                        start = perf_counter()
                        state = pipeline.invoke({"user_query": QUESTIONS[question - 1]})
                        duration = perf_counter() - start
                    ranking = (
                        [(r.chunk_id, r.score) for r in state["final_results"]],
                        [
                            (r.evidence_id, r.passage.chunk_id, r.rank)
                            for r in state["patient_experience_evidence"]
                        ],
                    )
                    if reference is not None and ranking != reference:
                        raise ValueError("Paired retrieval rankings differ")
                    reference = ranking
                    print(
                        json.dumps(
                            {
                                "question": question,
                                "rep": rep,
                                "shared": shared,
                                "retrieval_pipeline_s": duration,
                                "clinical": state["retrieval_trace"],
                                "experience": profile.candidates,
                                "selected": len(ranking[1]),
                                "stages": profile.stages,
                            }
                        ),
                        flush=True,
                    )


if __name__ == "__main__":
    main()
