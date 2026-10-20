"""Shared validated primitives and provenance categories."""

from enum import Enum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

Identifier = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class SourceType(str, Enum):
    AUTHORITATIVE_MEDICAL = "authoritative_medical"
    PATIENT_EXPERIENCE = "patient_experience"


class AgentType(str, Enum):
    DRUG = "drug"
    CLINICAL = "clinical"
    LAB = "lab"
