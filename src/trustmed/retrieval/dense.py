"""One embedding per chunk, exact in-memory cosine search, no vector database."""

from copy import deepcopy

import numpy as np

from trustmed.retrieval.config import DenseConfig
from trustmed.retrieval.embeddings import RetrievalEncoder, SentenceTransformerEncoder
from trustmed.schemas import Chunk, EvidenceItem, RetrievalResult


def _unit_vectors(values, expected_rows: int) -> np.ndarray:
    matrix = np.asarray(values, dtype=np.float64)
    if matrix.ndim != 2 or matrix.shape[0] != expected_rows or matrix.shape[1] == 0:
        raise ValueError("Encoder must return one nonempty vector per input text")
    if not np.isfinite(matrix).all():
        raise ValueError("Encoder returned non-finite vectors")
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    if (norms == 0).any():
        raise ValueError("Cosine similarity is undefined for a zero vector")
    return matrix / norms


class DenseRetriever:
    def __init__(
        self,
        chunks: list[Chunk],
        config: DenseConfig | None = None,
        *,
        model_name: str | None = None,
        encoder: RetrievalEncoder | None = None,
    ):
        self.config = (config or DenseConfig()).model_copy(deep=True)
        if model_name is not None:
            self.config = DenseConfig.model_validate(
                {**self.config.model_dump(), "model_name": model_name}
            )
        if len({c.chunk_id for c in chunks}) != len(chunks):
            raise ValueError("Duplicate chunk IDs are not allowed")
        self.chunks = [c.model_copy(deep=True) for c in chunks]
        self.encoder = encoder
        self._vectors: np.ndarray | None = None

    @property
    def model_info(self) -> dict:
        return deepcopy(getattr(self.encoder, "info", {"model_name": self.config.model_name}))

    def _encode_options(self) -> dict:
        return {
            "batch_size": self.config.batch_size,
            "convert_to_numpy": True,
            "normalize_embeddings": self.config.normalize_embeddings,
            "show_progress_bar": False,
        }

    def build_index(self) -> None:
        """Compute a fresh in-memory matrix. Empty corpora never load/download a model."""
        if not self.chunks:
            self._vectors = np.empty((0, 0))
            return
        if self.encoder is None:
            self.encoder = SentenceTransformerEncoder(self.config)
        vectors = self.encoder.encode_document(
            [c.text for c in self.chunks], **self._encode_options()
        )
        # Always normalize for cosine, even when the model-side normalization is disabled.
        self._vectors = _unit_vectors(vectors, len(self.chunks))

    def search(self, query: str, top_k: int | None = None) -> list[RetrievalResult]:
        k = self.config.default_top_k if top_k is None else top_k
        if k < 1:
            raise ValueError("top_k must be positive")
        if not query.strip() or not self.chunks:
            return []
        if self._vectors is None:
            self.build_index()
        vector = _unit_vectors(self.encoder.encode_query([query], **self._encode_options()), 1)
        if vector.shape[1] != self._vectors.shape[1]:
            raise ValueError("Query and document embedding dimensions differ")
        scores = np.clip(self._vectors @ vector[0], -1, 1)
        order = sorted(
            range(len(self.chunks)), key=lambda i: (-float(scores[i]), self.chunks[i].chunk_id)
        )
        results = []
        for rank, index in enumerate(order[:k], 1):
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
                    score=float(scores[index]),
                    rank=rank,
                    retriever="dense",
                    evidence=evidence,
                    metadata={
                        "section_title": chunk.metadata.get("section_title"),
                        "dense_config": self.config.model_dump(),
                        "model_info": self.model_info,
                        "similarity": "cosine",
                    },
                )
            )
        return results
