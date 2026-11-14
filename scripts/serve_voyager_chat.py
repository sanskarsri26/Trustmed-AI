"""Serve verified Voyager answers through the existing loopback chat protocol."""

import argparse
from pathlib import Path
from threading import Lock
from time import perf_counter

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from trustmed.db.session import session_factory
from trustmed.local_chat import LocalChatServer, handler_for
from trustmed.orchestration.pipeline import build_pipeline
from trustmed.orchestration.voyager import VoyagerGroundedGenerator
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.config import load_retrieval_config
from trustmed.retrieval.dense import DenseRetriever
from trustmed.retrieval.hybrid import HybridRetriever
from trustmed.schemas.common import SourceType
from trustmed.terminology.curated import CuratedTerminology
from trustmed.trustscore.scoring import Calibration
from trustmed.verification.grounded import postgres_provenance


class VoyagerChat:
    def __init__(self, chunks, embeddings, calibration=None):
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
        self.sessions = session_factory()
        self.generator = VoyagerGroundedGenerator()
        self.calibration = Calibration.load(calibration) if calibration else None
        self.lock = Lock()
        self.info = {"provider": "ASU_VOYAGER", "model": self.generator.metadata["model"]}

    def health(self):
        try:
            with self.sessions() as session:
                session.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return False
        return True

    def stream(self, request):
        if (
            request.messages[-1].role != "user"
            or sum(len(message.content) for message in request.messages) > 24000
        ):
            raise ValueError("Expected a bounded request ending in a user question")
        yield {"type": "evidence", "evidence": [], "retrieval_s": 0}
        start = perf_counter()
        try:
            with self.lock, self.sessions() as session:
                pipeline = build_pipeline(
                    self.terms,
                    self.retrievers,
                    **self.config.hybrid.model_dump(),
                    generator=self.generator,
                    verifier=self.generator.verify,
                    provenance=postgres_provenance(session),
                    calibration=self.calibration,
                )
                result = pipeline.invoke({"user_query": request.messages[-1].content})
        except Exception:
            yield {"type": "error", "error": "The verified Voyager pipeline is unavailable."}
            return
        answer = result["grounded_answer"]
        if not answer["verified_claims"] and any(
            item.startswith("Generation or verification could not complete")
            for item in answer["limitations"]
        ):
            yield {"type": "error", "error": "Voyager could not complete the answer. Try again."}
            return
        passages = {row.evidence_id: row.passage for row in result["grounding_request"].evidence}
        sources = [
            {
                "citation": row["evidence_id"],
                "chunk_id": row["chunk_id"],
                "document_id": row["document_id"],
                "title": passages[row["evidence_id"]].title or row["source_name"],
                "url": row["url"],
                "text": passages[row["evidence_id"]].passage_text,
            }
            for row in answer["citations"]
        ]
        calls = answer["model_metadata"].get("requests", [])
        totals = {}
        for field, key in (
            ("input_tokens", "prompt_tokens"),
            ("output_tokens", "completion_tokens"),
        ):
            values = [call["usage"][key] for call in calls if key in call.get("usage", {})]
            totals[field] = sum(values) if values else None
        elapsed = perf_counter() - start
        yield {"type": "token", "content": answer["answer_text"]}
        yield {
            "type": "done",
            "answer": answer["answer_text"],
            "evidence": sources,
            "trust_score": answer["trust_score"],
            "usage": totals,
            "timing": {
                "server_latency_s": elapsed,
                "server_ttft_s": elapsed,
                "server_generation_s": 0,
                "retrieval_s": 0,
                "model_eval_s": sum(call["latency_seconds"] for call in calls),
            },
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chunks", required=True, type=Path)
    parser.add_argument("--embeddings", required=True, type=Path)
    parser.add_argument("--calibration", type=Path)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    chat = VoyagerChat(args.chunks, args.embeddings, args.calibration)
    with LocalChatServer(("127.0.0.1", args.port), handler_for(chat)) as server:
        print(f"Voyager chat ready on http://127.0.0.1:{args.port}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
