"""Future retrieval result contract; no retrieval implementation."""

from typing import Any

from pydantic import Field

from .common import Contract, Identifier
from .evidence import EvidenceItem


class RetrievalResult(Contract):
    query: Identifier
    chunk_id: Identifier
    score: float
    rank: int = Field(ge=1)
    retriever: Identifier
    evidence: EvidenceItem | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
