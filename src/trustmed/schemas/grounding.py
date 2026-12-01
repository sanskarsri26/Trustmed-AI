"""Structured contracts for evidence-bound generation and publication."""

from datetime import date
from typing import Literal

from pydantic import Field, model_validator

from .common import Contract, Identifier, SourceType
from .evidence import EvidenceItem

SupportState = Literal[
    "SUPPORTED", "PARTIALLY_SUPPORTED", "UNSUPPORTED", "CONTRADICTED", "INSUFFICIENT"
]


class GroundingEvidence(Contract):
    evidence_id: str = Field(pattern=r"^E[1-9][0-9]*$")
    passage: EvidenceItem
    rank: int = Field(ge=1)

    @model_validator(mode="after")
    def authoritative_only(self):
        if self.passage.source_type != SourceType.AUTHORITATIVE_MEDICAL:
            raise ValueError("E citations require authoritative evidence")
        return self


class ExperienceEvidence(Contract):
    evidence_id: str = Field(pattern=r"^P[1-9][0-9]*$")
    passage: EvidenceItem
    rank: int = Field(ge=1)

    @model_validator(mode="after")
    def experience_only(self):
        if self.passage.source_type != SourceType.PATIENT_EXPERIENCE:
            raise ValueError("P citations require patient-experience evidence")
        return self


class PriorAnswerContext(Contract):
    assistant_message_id: Identifier
    text: str = Field(min_length=1, max_length=1500)
    role: Literal["CONVERSATIONAL_CONTEXT_ONLY"] = "CONVERSATIONAL_CONTEXT_ONLY"


class GroundingRequest(Contract):
    medication_aliases: dict[str, list[str]] = Field(default_factory=dict)
    medication_products: dict[str, list[str]] = Field(default_factory=dict)
    request_id: Identifier
    query: Identifier
    as_of: date
    entities: list[str]
    intents: list[str]
    specialist_statuses: dict[str, str]
    specialist_evidence: dict[str, list[str]] = Field(default_factory=dict)
    evidence: list[GroundingEvidence]
    diagnostic_plan: dict[str, str] = Field(default_factory=dict)
    patient_experience_evidence: list[ExperienceEvidence] = Field(default_factory=list)
    experience_query_reason: str = "not_configured"
    evidence_profile: dict[str, int]
    limitations: list[str]
    pipeline_version: str = "grounded-v1"
    generation_constraints: str = "Use supplied passages only. Preserve scope and uncertainty."
    user_asserted_relationship: tuple[Identifier, Identifier] | None = None
    prior_answer_context: PriorAnswerContext | None = None

    @model_validator(mode="after")
    def unique_evidence(self):
        for lane in (self.evidence, self.patient_experience_evidence):
            if len({row.evidence_id for row in lane}) != len(lane):
                raise ValueError("Grounding evidence IDs must be unique")
        return self


class GeneratedClaim(Contract):
    claim_id: Identifier
    text: Identifier
    evidence_ids: list[str]


class GroundedDraft(Contract):
    answer: str
    claims: list[GeneratedClaim]
    limitations: list[str]
    relationship_unestablished: bool = False


class ExperienceObservation(Contract):
    text: Identifier
    evidence_id: str = Field(pattern=r"^P[1-9][0-9]*$")


class ExperienceDraft(Contract):
    observations: list[ExperienceObservation]


class SupportJudgment(Contract):
    state: SupportState
    rationale: Identifier


class ExperienceSupportJudgment(SupportJudgment):
    supporting_quote: str


class ClinicalSupportJudgment(SupportJudgment):
    scope: Literal["PRESERVED", "BROADENED", "UNCLEAR"]


class VerifiedClaim(Contract):
    claim: GeneratedClaim
    state: SupportState
    verified_evidence_ids: list[str] = Field(default_factory=list)
    contradictory_evidence_ids: list[str] = Field(default_factory=list)
    verified_rule_ids: list[str] = Field(default_factory=list)
    rationale: str
    verification_model: str
    verification_version: str = "cited-passage-v1"
