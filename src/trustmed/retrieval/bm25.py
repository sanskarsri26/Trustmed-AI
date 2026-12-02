"""In-memory Okapi BM25 with positive Robertson IDF and deterministic tie ordering."""

import math
from collections import Counter
from copy import deepcopy

from trustmed.latency import timed
from trustmed.retrieval.config import BM25Config
from trustmed.retrieval.tokenization import tokenize
from trustmed.schemas import Chunk, EvidenceItem, RetrievalResult


class BM25Retriever:
    def __init__(self, chunks: list[Chunk], config: BM25Config | None = None):
        self.config = config or BM25Config()
        if len({c.chunk_id for c in chunks}) != len(chunks):
            raise ValueError("Duplicate chunk IDs are not allowed")
        self.chunks = [c.model_copy(deep=True) for c in chunks]
        self.frequencies = [Counter(self._tokens(c.text)) for c in self.chunks]
        self.lengths = [sum(counts.values()) for counts in self.frequencies]
        self.average_length = sum(self.lengths) / len(chunks) if chunks else 0
        self.document_frequency = Counter(t for counts in self.frequencies for t in counts)

    def _tokens(self, text: str) -> list[str]:
        return tokenize(
            text, lowercase=self.config.lowercase, remove_stopwords=self.config.remove_stopwords
        )

    @timed("bm25")
    def search(self, query: str, top_k: int | None = None) -> list[RetrievalResult]:
        k = self.config.default_top_k if top_k is None else top_k
        if k < 1:
            raise ValueError("top_k must be positive")
        if not query.strip():
            return []
        terms = set(self._tokens(query))
        if not terms or not self.average_length:
            return []
        n = len(self.chunks)
        scores = []
        for index, counts in enumerate(self.frequencies):
            score = 0.0
            for term in sorted(terms):
                frequency = counts[term]
                if not frequency:
                    continue
                df = self.document_frequency[term]
                idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
                norm = self.config.k1 * (
                    1 - self.config.b + self.config.b * self.lengths[index] / self.average_length
                )
                score += idf * frequency * (self.config.k1 + 1) / (frequency + norm)
            if score > 0:
                scores.append((index, score))
        scores.sort(key=lambda item: (-item[1], self.chunks[item[0]].chunk_id))
        results = []
        for rank, (index, score) in enumerate(scores[:k], 1):
            chunk = self.chunks[index]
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
                metadata=deepcopy(chunk.metadata),
            )
            results.append(
                RetrievalResult(
                    query=query,
                    chunk_id=chunk.chunk_id,
                    score=score,
                    rank=rank,
                    retriever="bm25",
                    evidence=evidence,
                    metadata={
                        "section_title": chunk.metadata.get("section_title"),
                        "bm25_config": self.config.model_dump(),
                    },
                )
            )
        return results
