"""General medical ontology entity contracts."""

from enum import Enum
from typing import Any

from pydantic import Field

from .common import Contract, Identifier


class EntityType(str, Enum):
    MEDICAL_CONDITION = "MedicalCondition"
    CLINICAL_FINDING = "ClinicalFinding"
    TREATMENT_OR_INTERVENTION = "TreatmentOrIntervention"
    PATIENT_CONTEXT = "PatientContext"
    LABORATORY_TEST = "LaboratoryTest"


class Entity(Contract):
    entity_id: Identifier
    entity_type: EntityType
    original_text: Identifier
    normalized_name: str | None = None
    terminology_system: str | None = None
    terminology_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
