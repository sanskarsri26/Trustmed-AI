"""Serve verified Voyager answers through the existing loopback chat protocol."""

import argparse
import json
import logging
import os
from contextlib import closing
from pathlib import Path
from threading import RLock
from time import perf_counter
from uuid import uuid4

from neo4j.exceptions import ConfigurationError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from trustmed.db.chat_history import PendingChatTurn
from trustmed.db.conversation import ADMIN_OWNER, PREVIEW_OWNER, PostgresConversationStore
from trustmed.db.experience import ExperienceRepository
from trustmed.db.session import session_factory
from trustmed.knowledge_graph.neo4j_projection import connect, database
from trustmed.latency import lane, span, startup_stage
from trustmed.local_chat import LocalChatServer, handler_for
from trustmed.orchestration.pipeline import build_pipeline
from trustmed.orchestration.voyager import VoyagerGroundedGenerator
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.config import load_retrieval_config
from trustmed.retrieval.dense import DenseRetriever, share_query_encoding
from trustmed.retrieval.experience import PatientExperienceRetriever
from trustmed.retrieval.experience_release import MINIMIZED_SCHEMA, load_minimized_experiences
from trustmed.retrieval.graph import GraphRetriever
from trustmed.retrieval.hybrid import HybridRetriever
from trustmed.schemas.common import SourceType
from trustmed.terminology.curated import CuratedTerminology
from trustmed.trustscore.scoring import Calibration
from trustmed.verification.grounded import postgres_provenance


class VoyagerChat:
    @startup_stage
    def __init__(
        self,
        chunks,
        embeddings,
        calibration=None,
        *,
        experience_artifacts=None,
        selected_experience=None,
        experience_release_summary=None,
    ):
        config = load_retrieval_config(Path("configs/retrieval.yaml"))
        dense = DenseRetriever.from_artifacts(chunks, embeddings, config.dense)
        if any(chunk.source_type != SourceType.AUTHORITATIVE_MEDICAL for chunk in dense.chunks):
            raise ValueError("Expected authoritative chunks")
        bm25 = BM25Retriever(dense.chunks, config.bm25)
        self.retrievers = {
            "bm25": bm25,
            "dense": dense,
            "hybrid": HybridRetriever(bm25, dense, **config.hybrid.model_dump()),
        }
        self.config = config
        self.terms = CuratedTerminology(Path("configs/terminology_demo.yaml"))
        self.aliases = {}
        for (_, alias), (system, candidate) in self.terms.concepts.items():
            self.aliases.setdefault((system, str(candidate["id"])), []).append(alias)
        self.sessions = session_factory()
        self.experience_artifacts = experience_artifacts
        self.selected_experience = selected_experience
        self.history_token = os.getenv("TRUSTMED_LOCAL_ADMIN_TOKEN")
        if self.history_token and (
            len(self.history_token) < 32 or not self.history_token.isascii()
        ):
            raise ValueError("TRUSTMED_LOCAL_ADMIN_TOKEN must be at least 32 ASCII characters")
        self.conversations = PostgresConversationStore(
            self.sessions, owner_id=ADMIN_OWNER if self.history_token else PREVIEW_OWNER
        )
        self.generator = VoyagerGroundedGenerator()
        self.calibration = Calibration.load(calibration) if calibration else None
        self.lock = RLock()
        self.driver = None
        self.info = {"provider": "ASU_VOYAGER", "model": self.generator.metadata["model"]}
        if experience_release_summary is not None:
            self.info["experience_release"] = experience_release_summary

    def close(self):
        if self.driver is not None:
            self.driver.close()
        self.generator.close()

    def search(self, query, *, scope=(), product_scope=None):
        """Load the independent experience lane only for an eligible question."""
        selected = getattr(self, "selected_experience", None)
        if selected is not None:
            kwargs = {"product_scope": product_scope} if product_scope else {}
            # Both validated releases use the same pinned encoder. Only share its
            # weights, never the corpus matrices or a previous request's query.
            dense = getattr(self, "retrievers", {}).get("dense")
            if (
                dense is not None
                and selected.dense is not None
                and selected.dense.config == dense.config
            ):
                selected.dense.encoder = dense.encoder or selected.dense.encoder
            with lane("experience"):
                return selected.search(query, scope=scope, **kwargs)
        try:
            with self.sessions() as session:
                chunks = ExperienceRepository(session).list_chunks()
        except SQLAlchemyError:
            raise RuntimeError("Experience storage unavailable") from None
        if self.experience_artifacts:
            try:
                retriever = PatientExperienceRetriever(
                    chunks, self.config, artifacts=self.experience_artifacts
                )
                return retriever.search(query, scope=scope, product_scope=product_scope)
            except (OSError, ValueError, RuntimeError, KeyError, TypeError, ImportError, EOFError):
                logging.warning("experience_retrieval status=dense_unavailable fallback=bm25")
        return PatientExperienceRetriever(chunks, self.config).search(
            query, scope=scope, product_scope=product_scope
        )

    def health(self):
        try:
            with self.sessions() as session:
                session.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return False
        return True

    def stream(self, request, *, trace=None):
        if not getattr(self, "history_token", None):
            yield from self._stream(request, self.conversations, trace=trace)
            return
        yield {"type": "evidence", "evidence": [], "retrieval_s": 0}
        request_id = str(request.request_id or uuid4())
        try:
            with self.lock:
                replay = self.conversations.completed_request(request_id)
                if replay is None:
                    pending = PendingChatTurn(self.conversations)
                    for event in self._stream(request, pending, trace=trace):
                        if event["type"] == "done":
                            with span("history.complete"):
                                pending.complete(event, request_id, self.terms)
                            break
                        if event["type"] == "error":
                            yield event
                            return
                        if event["type"] == "progress":
                            yield event
                    else:
                        raise RuntimeError("Missing completed response")
                else:
                    event = replay["event"]
                    if replay["question"] != request.messages[-1].content or (
                        request.conversation_id
                        and str(request.conversation_id) != event["conversation_id"]
                    ):
                        yield {"type": "error", "error": "This request ID was already used."}
                        return
        except (LookupError, RuntimeError, SQLAlchemyError):
            yield {"type": "error", "error": "The conversation could not be saved. Try again."}
            return
        yield {"type": "token", "content": event["answer"]}
        yield event

    def _stream(self, request, store, *, trace=None):
        if (
            request.messages[-1].role != "user"
            or sum(len(message.content) for message in request.messages) > 24000
        ):
            raise ValueError("Expected a bounded request ending in a user question")
        yield {"type": "evidence", "evidence": [], "retrieval_s": 0}
        start = perf_counter()
        try:
            with self.lock, self.sessions() as session:
                key = str(request.conversation_id) if request.conversation_id else None
                if key is not None and store.get_conversation(key) is None:
                    yield {"type": "error", "error": "Conversation not found. Start a new chat."}
                    return
                key = key or store.create_conversation()
                retrievers = dict(self.retrievers)
                try:
                    if getattr(self, "driver", None) is None:
                        self.driver = connect()
                except (ConfigurationError, ValueError):
                    graph_configured = False
                else:
                    graph_configured = True
                    retrievers["graph"] = GraphRetriever(
                        self.driver, database(), session, self.aliases
                    )
                pipeline = build_pipeline(
                    self.terms,
                    retrievers,
                    graph_configured=graph_configured,
                    experience_retriever=self,
                    **self.config.hybrid.model_dump(),
                    generator=self.generator,
                    verifier=self.generator.verify,
                    provenance=postgres_provenance(session),
                    calibration=self.calibration,
                    conversation_store=store,
                )
                inputs = {"user_query": request.messages[-1].content, "conversation_id": key}
                if request.request_id:
                    inputs["request_id"] = str(request.request_id)
                retrieval_start = generation_start = None
                retrieval_s = generation_s = 0.0
                result = {}
                with (
                    share_query_encoding(),
                    closing(pipeline.stream(inputs, stream_mode="values")) as updates,
                ):
                    for result in updates:
                        if result.get("retrieval_plan") and retrieval_start is None:
                            retrieval_start = perf_counter()
                        if result.get("grounding_request") and generation_start is None:
                            generation_start = perf_counter()
                            if retrieval_start is not None:
                                retrieval_s = generation_start - retrieval_start
                            yield {"type": "progress", "stage": "checking_evidence"}
                        if result.get("grounded_answer") and generation_start and not generation_s:
                            generation_s = perf_counter() - generation_start
                logging.info(
                    "retrieval mode=%s candidates=%s status=%s experience=%s",
                    result.get("mode", "not_run"),
                    result.get("retrieval_trace", {}),
                    result.get("retrieval_status", {}),
                    result.get("experience_query_reason", "not_run"),
                )
                if trace is not None:
                    trace(result)
        except Exception:
            yield {"type": "error", "error": "The verified Voyager pipeline is unavailable."}
            return
        answer = result.get("grounded_answer") or {
            "answer_text": result["final_response"],
            "verified_claims": [],
            "limitations": [],
            "citations": [],
            "model_metadata": {},
            "trust_score": {"status": "NO_FACTUAL_CLAIMS"},
        }
        if not answer["verified_claims"] and any(
            item.startswith("Generation or verification could not complete")
            for item in answer["limitations"]
        ):
            yield {"type": "error", "error": "Voyager could not complete the answer. Try again."}
            return
        grounding = result.get("grounding_request")
        passages = (
            {
                row.evidence_id: row.passage
                for row in (*grounding.evidence, *grounding.patient_experience_evidence)
            }
            if grounding
            else {}
        )
        sources = [
            {
                "citation": row["evidence_id"],
                "chunk_id": row["chunk_id"],
                "document_id": row["document_id"],
                "title": passages[row["evidence_id"]].title or row["source_name"],
                "url": row["url"],
                "text": passages[row["evidence_id"]].passage_text,
            }
            for row in (*answer["citations"], *answer.get("patient_experience_citations", []))
        ]
        calls = answer["model_metadata"].get("requests", [])
        totals = {}
        for field, usage_key in (
            ("input_tokens", "prompt_tokens"),
            ("output_tokens", "completion_tokens"),
        ):
            values = [
                call["usage"][usage_key] for call in calls if usage_key in call.get("usage", {})
            ]
            totals[field] = sum(values) if values else None
        elapsed = perf_counter() - start
        yield {"type": "token", "content": answer["answer_text"]}
        yield {
            "type": "done",
            "answer": answer["answer_text"],
            "evidence": sources,
            "trust_score": answer["trust_score"],
            "trust_score_v2": answer.get("trust_score_v2"),
            "answer_relevance": answer.get("answer_relevance"),
            "experience_audit": answer.get("experience_metadata"),
            "limitations": answer["limitations"],
            "conversation_id": key,
            "usage": totals,
            "timing": {
                "voyager_calls": len(calls),
                "candidates": result.get("retrieval_trace", {}),
                "server_latency_s": elapsed,
                "server_ttft_s": elapsed,
                "server_generation_s": generation_s,
                "retrieval_s": retrieval_s,
                "model_eval_s": sum(call["latency_seconds"] for call in calls),
            },
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chunks", type=Path)
    parser.add_argument("--embeddings", type=Path)
    parser.add_argument("--calibration", type=Path)
    parser.add_argument("--experience-chunks", type=Path)
    parser.add_argument("--experience-embeddings", type=Path)
    parser.add_argument("--experience-release", choices=[MINIMIZED_SCHEMA])
    parser.add_argument("--check-experience-release", action="store_true")
    parser.add_argument("--experience-check-query")
    parser.add_argument(
        "--allow-minimized-experience",
        action="store_true",
        help="Use only after written permission covers hosted inference and excerpt display",
    )
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    if bool(args.experience_chunks) != bool(args.experience_embeddings):
        parser.error("Supply both experience artifact paths")
    artifacts = (
        (args.experience_chunks, args.experience_embeddings) if args.experience_chunks else None
    )
    if args.experience_check_query and not args.check_experience_release:
        parser.error("--experience-check-query requires --check-experience-release")
    if args.allow_minimized_experience and not args.experience_release:
        parser.error("--allow-minimized-experience requires --experience-release")
    selected_experience = None
    experience_release_summary = None
    if args.experience_release:
        if artifacts is None:
            parser.error("An explicit experience release requires both experience artifact paths")
        try:
            config = load_retrieval_config(Path("configs/retrieval.yaml"))
            retriever, summary = load_minimized_experiences(config, *artifacts)
        except ValueError as exc:
            parser.error(str(exc))
        if not args.check_experience_release and not args.allow_minimized_experience:
            parser.error("Hosted processing and browser display are disabled for this release")
        if args.experience_check_query:
            query = args.experience_check_query
            summary["retrieval"] = {
                "bm25_candidates": len(retriever.bm25.search(query, top_k=summary["chunks"])),
                "dense_candidates": len(retriever.dense.search(query, top_k=summary["chunks"])),
                "fused": [
                    {
                        "citation": row.evidence_id,
                        "methods": row.passage.metadata["retrieval_methods"],
                    }
                    for row in retriever.search(query)
                ],
            }
        if args.check_experience_release:
            print(json.dumps(summary))
            return
        selected_experience = retriever
        experience_release_summary = summary
    elif args.check_experience_release:
        parser.error("--check-experience-release requires --experience-release")
    if args.chunks is None or args.embeddings is None:
        parser.error("Supply both authoritative artifact paths")
    chat = VoyagerChat(
        args.chunks,
        args.embeddings,
        args.calibration,
        experience_artifacts=artifacts if selected_experience is None else None,
        selected_experience=selected_experience,
        experience_release_summary=experience_release_summary,
    )
    with closing(chat), LocalChatServer(("127.0.0.1", args.port), handler_for(chat)) as server:
        print(f"Voyager chat ready on http://127.0.0.1:{args.port}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
