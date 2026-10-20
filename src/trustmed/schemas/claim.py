"""Ontology relationships and extracted claim contracts."""

from enum import Enum
from typing import Any

from pydantic import Field

from .common import Contract, Identifier


class Relationship(str, Enum):
    HAS_FINDING = "HAS_FINDING"
    USED_FOR = "USED_FOR"
    HAS_RISK = "HAS_RISK"
    CONTRAINDICATED_FOR = "CONTRAINDICATED_FOR"
    INTERACTS_WITH = "INTERACTS_WITH"
    ASSESSES = "ASSESSES"
    EXTRACTED_FROM = "EXTRACTED_FROM"
    SUPPORTS_CLAIM = "SUPPORTS_CLAIM"
    CHALLENGES_CLAIM = "CHALLENGES_CLAIM"


class Polarity(str, Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    UNKNOWN = "unknown"


class Certainty(str, Enum):
    CERTAIN = "certain"
    PROBABLE = "probable"
    POSSIBLE = "possible"
    UNKNOWN = "unknown"


class MedicalClaim(Contract):
    claim_id: Identifier
    subject_id: Identifier
    relationship: Relationship
    target_id: Identifier
    polarity: Polarity = Polarity.UNKNOWN
    certainty: Certainty = Certainty.UNKNOWN
    temporality: str | None = None
    patient_context: dict[str, Any] | None = None
    evidence_ids: list[Identifier] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
