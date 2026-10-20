"""Citable evidence passage contract."""

from datetime import datetime
from typing import Any

from pydantic import Field

from .common import Contract, Identifier, SourceType


class EvidenceItem(Contract):
    evidence_id: Identifier
    document_id: Identifier
    chunk_id: Identifier | None = None
    source_name: Identifier
    source_type: SourceType
    evidence_kind: str | None = None
    passage_text: Identifier
    title: str | None = None
    url: str | None = None
    published_at: datetime | None = None
    retrieved_at: datetime
    metadata: dict[str, Any] = Field(default_factory=dict)
