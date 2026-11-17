"""Rank anecdotal passages in a corpus independent of clinical retrieval."""

import re

from trustmed.ingestion.experience import digest
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.dense import DenseRetriever
from trustmed.retrieval.fusion import fuse_rankings
from trustmed.schemas.common import SourceType
from trustmed.schemas.grounding import ExperienceEvidence
from trustmed.terminology.query_matching import resolve_aliases

EXPERIENCE_QUERY = re.compile(
    r"\b(?:lived experiences?|patient experiences?|side[- ]effect experiences?|"
    r"firsthand accounts?|personal accounts?|(?:patients|people|users|others)['’]s? experiences?|"
    r"what (?:is|was) it like|patient reports? (?:consistent|align)|"
    r"(?:patients|people|users|others|reviewers|reviews)\s+"
    r"(?:say|feel|report(?:ed)?|experienc(?:e|ed)|describ(?:e|ed)|notic(?:e|ed)))\b",
    re.I,
)
PROOF_QUESTION = re.compile(
    r"\b(?:do|does|can|could|are)\s+(?:those\s+)?(?:patient\s+)?"
    r"(?:reports?|experiences?|anecdotes?)\b[^?;]*\b(?:prove|establish|clinically proven)\b",
    re.I,
)


def requests_experiences(query):
    return bool(EXPERIENCE_QUERY.search(query) and not PROOF_QUESTION.search(query))


class PatientExperienceRetriever:
    def __init__(self, chunks, config, *, dense=False, encoder=None, artifacts=None):
        unique = {}
        for chunk in chunks:
            if chunk.source_type != SourceType.PATIENT_EXPERIENCE:
                raise ValueError("Experience retrieval requires patient-experience chunks")
            unique.setdefault(digest(" ".join(chunk.text.casefold().split())), chunk)
        self.bm25 = BM25Retriever(list(unique.values()), config.bm25)
        self.dense = (
            DenseRetriever(self.bm25.chunks, config.dense, encoder=encoder) if dense else None
        )
        if artifacts is not None:
            snapshot, matrix = artifacts
            saved = DenseRetriever.from_artifacts(snapshot, matrix, config.dense, encoder=encoder)
            canonical = {chunk.chunk_id: chunk for chunk in self.bm25.chunks}
            if {chunk.chunk_id: chunk for chunk in saved.chunks} != canonical:
                raise ValueError("Experience embedding snapshot differs from PostgreSQL")
            self.dense = saved
        self.fusion = config.hybrid

    def search(self, query, top_k=3, *, scope=()):
        def in_scope(rows):
            if not scope:
                return rows
            return [
                row
                for row in rows
                if resolve_aliases(row.evidence.passage_text, (("topic", scope),))
            ]

        depth = len(self.bm25.chunks) if scope else max(top_k, self.fusion.candidate_k)
        if not depth:
            return []
        results = in_scope(self.bm25.search(query, top_k=depth))
        if self.dense:
            results = fuse_rankings(
                query,
                {"bm25": results, "dense": in_scope(self.dense.search(query, depth))},
                top_k=top_k,
                rrf_k=self.fusion.rrf_k,
            )
        return [
            ExperienceEvidence(
                evidence_id=f"P{index}",
                rank=row.rank,
                passage=row.evidence.model_copy(
                    update={
                        "metadata": {
                            **row.evidence.metadata,
                            "retrieval_methods": row.metadata.get(
                                "retrieval_methods", [row.retriever]
                            ),
                        }
                    }
                ),
            )
            for index, row in enumerate(results[:top_k], 1)
        ]
