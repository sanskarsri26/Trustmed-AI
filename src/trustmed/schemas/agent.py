"""Future specialist response contract; no agent implementation."""

from typing import Any

from pydantic import Field

from .claim import MedicalClaim
from .common import AgentType, Contract, Identifier
from .entity import Entity
from .evidence import EvidenceItem


class AgentResponse(Contract):
    agent: AgentType
    interpreted_query: Identifier
    entities: list[Entity] = Field(default_factory=list)
    claims: list[MedicalClaim] = Field(default_factory=list)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
