"""One-hop graph retrieval backed by canonical PostgreSQL claims and chunks."""

import re

from sqlalchemy import select

from trustmed.db.knowledge import claims
from trustmed.db.repositories import CorpusRepository
from trustmed.schemas import EvidenceItem, RetrievalResult

CONCEPTS = """
MATCH (e:MedicalEntity)
RETURN e.entity_id AS id, e.canonical_name AS name, e.system AS system,
       e.terminology_id AS code
"""
EDGES = """
MATCH (s:MedicalEntity)-[r]->(o:MedicalEntity)
WHERE type(r) IN $predicates AND (s.entity_id IN $ids OR o.entity_id IN $ids)
MATCH (:TrustMedChunk {chunk_id: r.chunk_id})-[:FROM_DOCUMENT]->(d:TrustMedDocument)
RETURN s.entity_id AS subject, o.entity_id AS object, s.canonical_name AS subject_name,
       o.canonical_name AS object_name, type(r) AS predicate, r.claim_id AS claim_id,
       r.chunk_id AS chunk_id, d.document_id AS document_id
"""
PRIORITY = {"USED_FOR": 3, "ASSESSES": 2, "HAS_FINDING": 1}


class GraphRetriever:
    def __init__(self, driver, database, session, aliases=None):
        self.driver = driver
        self.database = database
        self.session = session
        self.repository = CorpusRepository(session)
        self.aliases = aliases or {}

    def resolve(self, query):
        normalized = " ".join(query.casefold().split())
        rows = self.driver.execute_query(CONCEPTS, database_=self.database).records
        hits = []
        for row in rows:
            names = [row["name"], *self.aliases.get((row["system"], row["code"]), ())]
            for name in names:
                pattern = re.escape(" ".join(name.casefold().split()))
                hits.extend(
                    (match.start(), match.end(), row["id"])
                    for match in re.finditer(rf"(?<!\w){pattern}(?!\w)", normalized)
                )
        return sorted(
            {
                ident
                for start, end, ident in hits
                if not any(a <= start and end <= b and (a, b) != (start, end) for a, b, _ in hits)
            }
        )

    def search(self, query, top_k=5):
        if top_k <= 0:
            raise ValueError("top_k must be positive")
        if not query.strip() or not (ids := self.resolve(query)):
            return []
        rows = self.driver.execute_query(
            EDGES, ids=ids, predicates=list(PRIORITY), database_=self.database
        ).records
        results = []
        seen = set()
        for row in sorted(
            (r for r in rows if r["claim_id"]),
            key=lambda r: (-PRIORITY[r["predicate"]], r["chunk_id"], r["claim_id"]),
        ):
            if row["chunk_id"] in seen:
                continue
            claim = (
                self.session.execute(select(claims).where(claims.c.claim_id == row["claim_id"]))
                .mappings()
                .one_or_none()
            )
            if not claim or (
                claim["subject_id"],
                claim["target_id"],
                claim["relationship"],
                claim["chunk_id"],
            ) != (row["subject"], row["object"], row["predicate"], row["chunk_id"]):
                continue
            chunk = self.repository.get_chunk(row["chunk_id"])
            if not chunk or chunk.document_id != row["document_id"] or not chunk.url:
                continue
            start, end = claim["start_char"], claim["end_char"]
            if (
                not 0 <= start < end <= len(chunk.text)
                or chunk.text[start:end] != claim["sentence"]
            ):
                continue
            seen.add(chunk.chunk_id)
            outgoing = row["subject"] in ids
            score = PRIORITY[row["predicate"]]
            metadata = {
                "retrieval_method": "graph",
                "predicate": row["predicate"],
                "subject_entity_id": row["subject"],
                "object_entity_id": row["object"],
                "query_entity_id": row["subject"] if outgoing else row["object"],
                "resolved_concept": row["subject_name"] if outgoing else row["object_name"],
                "connected_concept": row["object_name"] if outgoing else row["subject_name"],
                "direction": "outgoing" if outgoing else "incoming",
                "claim_id": row["claim_id"],
                "graph_score": score,
                "start_char": start,
                "end_char": end,
                "supporting_text": claim["sentence"],
            }
            evidence = EvidenceItem(
                evidence_id="evidence-" + chunk.chunk_id,
                document_id=chunk.document_id,
                chunk_id=chunk.chunk_id,
                source_name=chunk.source_name,
                source_type=chunk.source_type,
                evidence_kind=chunk.evidence_kind,
                passage_text=chunk.text,
                title=chunk.title,
                url=chunk.url,
                published_at=chunk.published_at,
                retrieved_at=chunk.retrieved_at,
                metadata={**chunk.metadata, **metadata},
            )
            results.append(
                RetrievalResult(
                    query=query,
                    chunk_id=chunk.chunk_id,
                    score=score,
                    rank=len(results) + 1,
                    retriever="graph",
                    evidence=evidence,
                    metadata=metadata,
                )
            )
            if len(results) == top_k:
                break
        return results
