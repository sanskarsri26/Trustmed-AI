"""Structured specialist evidence response contracts."""

from typing import Any, Literal

from pydantic import Field

from .claim import MedicalClaim
from .common import AgentType, Contract, Identifier
from .entity import Entity
from .evidence import EvidenceItem


class SpecialistObservation(Contract):
    observation_type: Literal["source_passage", "stored_relationship"]
    text: Identifier
    evidence_ids: list[Identifier]
    predicate: str | None = None
    source_claim_id: str | None = None
    subject_entity_id: str | None = None
    object_entity_id: str | None = None


class AgentResponse(Contract):
    agent: AgentType
    interpreted_query: Identifier
    status: Literal["COMPLETED", "NO_RELEVANT_EVIDENCE", "NOT_APPLICABLE", "ERROR"] | None = None
    observations: list[SpecialistObservation] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    entities: list[Entity] = Field(default_factory=list)
    claims: list[MedicalClaim] = Field(default_factory=list)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
