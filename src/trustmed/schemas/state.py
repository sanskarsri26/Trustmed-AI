"""Future orchestration state and evidence-strength score contracts only."""

from typing import Any

from pydantic import Field

from .claim import MedicalClaim
from .common import AgentType, Contract, Identifier
from .entity import Entity
from .evidence import EvidenceItem


class TrustScoreBreakdown(Contract):
    source_authority: float | None = None
    evidence_quality: float | None = None
    agreement: float | None = None
    recency: float | None = None
    relevance: float | None = None
    citation_coverage: float | None = None
    conflict_penalty: float | None = None
    patient_evidence_weight: float | None = None
    final_score: float | None = None


class TrustMedState(Contract):
    user_query: Identifier
    conversation_id: str | None = None
    resolved_query: str | None = None
    reference_resolution: str = "DISABLED"
    memory_status: str = "DISABLED"
    memory_trace: dict[str, Any] = Field(default_factory=dict)
    selected_agents: list[AgentType] = Field(default_factory=list)
    entities: list[Entity] = Field(default_factory=list)
    claims: list[MedicalClaim] = Field(default_factory=list)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    trustscore: TrustScoreBreakdown | None = None
    final_response: str | None = None
    warnings: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
