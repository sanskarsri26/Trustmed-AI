"""Inspect query routing, cited retrieval evidence, and specialist responses."""

import argparse
import json
import os
from contextlib import ExitStack
from pathlib import Path

from trustmed.orchestration.pipeline import PipelineState, build_pipeline
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.config import load_retrieval_config
from trustmed.retrieval.dense import DenseRetriever
from trustmed.retrieval.hybrid import HybridRetriever
from trustmed.terminology.curated import CuratedTerminology


def smoke_audit(result):
    return {
        "query": result["user_query"],
        "resolved_entities": result["grounding_request"].entities,
        "intents": result["grounding_request"].intents,
        "retrieval_counts": result["retrieval_trace"],
        "fused_evidence_ids": [
            row.evidence.evidence_id for row in result["final_results"] if row.evidence
        ],
        "specialists": [agent.value for agent in result["specialist_plan"]],
        "evidence_sent": result["grounding_request"].model_dump(mode="json")["evidence"],
        "experience_evidence_sent": result["grounding_request"].model_dump(mode="json")[
            "patient_experience_evidence"
        ],
        **result["grounded_answer"],
    }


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
    parser.add_argument("--with-experiences", action="store_true")
    parser.add_argument("--experience-dense", action="store_true")
    parser.add_argument("--experience-chunks", type=Path)
    parser.add_argument("--experience-embeddings", type=Path)
    parser.add_argument("--generate", action="store_true", help="Generate a verified answer")
    parser.add_argument("--provider", choices=("voyager", "sol"))
    parser.add_argument("--sol-endpoint", help="Loopback address for the legacy Sol provider")
    parser.add_argument("--calibration", type=Path)
    parser.add_argument("--request-id")
    parser.add_argument("--write-grounding-request", type=Path)
    parser.add_argument("--write-smoke-audit", type=Path)
    args = parser.parse_args()
    if args.top_k < 1 or not args.query.strip():
        parser.error("Supply a nonempty query and positive --top-k")
    generate = args.generate or bool(args.sol_endpoint)
    provider = args.provider or (
        "sol" if args.sol_endpoint else os.getenv("TRUSTMED_GENERATION_PROVIDER", "voyager")
    )
    if generate and provider not in {"voyager", "sol"}:
        parser.error("Generation provider must be voyager or sol")
    if generate and (provider == "sol") != bool(args.sol_endpoint):
        parser.error("--sol-endpoint is required for the Sol provider only")
    if args.write_smoke_audit and not generate:
        parser.error("--write-smoke-audit requires generation")
    if args.experience_dense and not args.with_experiences:
        parser.error("--experience-dense requires --with-experiences")
    artifacts = None
    if args.experience_chunks or args.experience_embeddings:
        if not (args.with_experiences and args.experience_chunks and args.experience_embeddings):
            parser.error("Supply both experience artifact paths with --with-experiences")
        artifacts = (args.experience_chunks, args.experience_embeddings)
    config = load_retrieval_config(args.config)
    terminology = CuratedTerminology(args.mapping)
    dense = DenseRetriever.from_artifacts(args.chunks, args.embeddings, config.dense)
    from trustmed.schemas.common import SourceType

    if any(chunk.source_type != SourceType.AUTHORITATIVE_MEDICAL for chunk in dense.chunks):
        parser.error("Clinical retrieval requires an authoritative corpus")
    bm25 = BM25Retriever(dense.chunks, config.bm25)
    hybrid = HybridRetriever(bm25, dense, **config.hybrid.model_dump())
    retrievers = {"bm25": bm25, "dense": dense, "hybrid": hybrid}
    with ExitStack() as stack:
        generation = {}
        experience = None
        if args.with_experiences:
            from trustmed.db.experience import ExperienceRepository
            from trustmed.db.session import session_factory
            from trustmed.retrieval.experience import PatientExperienceRetriever

            class ExperienceSearch:
                def search(self, query):
                    from sqlalchemy.exc import SQLAlchemyError

                    try:
                        with session_factory()() as experience_session:
                            chunks = ExperienceRepository(experience_session).list_chunks()
                    except SQLAlchemyError:
                        raise RuntimeError("Experience corpus unavailable") from None
                    return PatientExperienceRetriever(
                        chunks, config, dense=args.experience_dense, artifacts=artifacts
                    ).search(query)

            experience = ExperienceSearch()
        session = None
        if generate or args.with_graph or args.mode == "graph":
            from trustmed.db.session import session_factory

            session = stack.enter_context(session_factory()())
        if args.with_graph or args.mode == "graph":
            from trustmed.knowledge_graph.neo4j_projection import connect, database
            from trustmed.retrieval.graph import GraphRetriever

            aliases = {}
            for (_, alias), (system, candidate) in terminology.concepts.items():
                aliases.setdefault((system, str(candidate["id"])), []).append(alias)
            driver = stack.enter_context(connect())
            retrievers["graph"] = GraphRetriever(driver, database(), session, aliases)
        if generate:
            from trustmed.orchestration.grounding import GenerationError
            from trustmed.trustscore.scoring import Calibration
            from trustmed.verification.grounded import postgres_provenance

            try:
                if provider == "sol":
                    from trustmed.orchestration.grounding import QwenSolGenerator

                    generator = QwenSolGenerator(args.sol_endpoint)
                else:
                    from trustmed.orchestration.voyager import VoyagerGroundedGenerator

                    generator = VoyagerGroundedGenerator()
            except GenerationError as exc:
                parser.error(str(exc))
            generation = {
                "generator": generator,
                "verifier": generator.verify,
                "provenance": postgres_provenance(session),
                "calibration": Calibration.load(args.calibration) if args.calibration else None,
            }
        pipeline = build_pipeline(
            terminology,
            retrievers,
            experience_retriever=experience,
            **config.hybrid.model_dump(),
            **generation,
        )
        result = pipeline.invoke(
            {
                "user_query": args.query,
                "mode": args.mode,
                "top_k": args.top_k,
                "request_id": args.request_id,
            }
        )
        if args.write_grounding_request:
            from trustmed.orchestration.grounding import build_grounding_request

            request = result.get("grounding_request") or build_grounding_request(
                PipelineState.model_validate(result)
            )
            with args.write_grounding_request.open("a", encoding="utf-8") as handle:
                handle.write(request.model_dump_json() + "\n")
        if generate:
            from trustmed.orchestration.finalization import FinalAnswer

            answer = FinalAnswer.model_validate(result["grounded_answer"])
            if args.write_smoke_audit:
                with args.write_smoke_audit.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(smoke_audit(result), ensure_ascii=False) + "\n")
            print(answer.model_dump_json(indent=2))
        else:
            print(PipelineState.model_validate(result).model_dump_json(indent=2, exclude_none=True))


if __name__ == "__main__":
    main()
