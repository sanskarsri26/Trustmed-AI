from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from trustmed.schemas import (
    AgentResponse,
    AgentType,
    Chunk,
    Document,
    Entity,
    EvidenceItem,
    MedicalClaim,
    RetrievalResult,
    TrustMedState,
    TrustScoreBreakdown,
)


def provenance():
    return dict(
        document_id="d1",
        source_name="MedlinePlus",
        source_type="authoritative_medical",
        retrieved_at=datetime.now(timezone.utc),
        url="https://medlineplus.gov/diabetes.html",
    )


def test_all_contracts_round_trip():
    source = provenance()
    evidence = EvidenceItem(**source, evidence_id="e1", passage_text="A cited passage")
    entity = Entity(entity_id="x1", entity_type="MedicalCondition", original_text="diabetes")
    claim = MedicalClaim(
        claim_id="c1",
        subject_id="x1",
        relationship="HAS_FINDING",
        target_id="x2",
        evidence_ids=["e1"],
    )
    models = [
        Document(**source, raw_text="Text", content_hash="a" * 64),
        Chunk(**source, chunk_id="k1", text="Text", chunk_index=0),
        entity,
        claim,
        evidence,
        RetrievalResult(
            query="query", chunk_id="k1", score=0.8, rank=1, retriever="future", evidence=evidence
        ),
        AgentResponse(
            agent="clinical",
            interpreted_query="query",
            entities=[entity],
            claims=[claim],
            evidence=[evidence],
        ),
        TrustScoreBreakdown(),
        TrustMedState(
            user_query="query",
            selected_agents=["drug", "clinical", "lab"],
            entities=[entity],
            claims=[claim],
            evidence=[evidence],
        ),
    ]
    for model in models:
        assert type(model).model_validate_json(model.model_dump_json()) == model


def test_agents_and_independent_defaults():
    assert {a.value for a in AgentType} == {"drug", "clinical", "lab"}
    with pytest.raises(ValidationError):
        AgentResponse(agent="patient_experience", interpreted_query="query")
    first = TrustMedState(user_query="q")
    first.warnings.append("warning")
    assert TrustMedState(user_query="q").warnings == []


@pytest.mark.parametrize("kwargs", [{"rank": 0, "score": 1}, {"rank": 1, "score": float("nan")}])
def test_retrieval_validation(kwargs):
    with pytest.raises(ValidationError):
        RetrievalResult(query="q", chunk_id="k", retriever="future", **kwargs)


def test_document_validation():
    with pytest.raises(ValidationError):
        Document(**provenance(), raw_text=" ", content_hash="invalid")
    with pytest.raises(ValidationError):
        Chunk(**provenance(), chunk_id="k", text="text", chunk_index=-1)


def test_patient_evidence_distinct():
    source = {**provenance(), "source_type": "patient_experience"}
    assert EvidenceItem(**source, evidence_id="e", passage_text="Experience").source_type.value == (
        "patient_experience"
    )
