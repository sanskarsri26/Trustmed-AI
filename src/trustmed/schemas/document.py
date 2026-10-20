"""Documents and future chunks preserve source provenance."""

from datetime import datetime
from typing import Any

from pydantic import Field

from .common import Contract, Identifier, SourceType


class Document(Contract):
    document_id: Identifier
    source_name: Identifier
    source_type: SourceType
    title: str | None = None
    url: str | None = None
    raw_text: Identifier
    retrieved_at: datetime
    published_at: datetime | None = None
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    metadata: dict[str, Any] = Field(default_factory=dict)


class Chunk(Contract):
    chunk_id: Identifier
    document_id: Identifier
    text: Identifier
    source_name: Identifier
    source_type: SourceType
    title: str | None = None
    url: str | None = None
    evidence_kind: str | None = None
    published_at: datetime | None = None
    retrieved_at: datetime
    chunk_index: int = Field(ge=0)
    metadata: dict[str, Any] = Field(default_factory=dict)
