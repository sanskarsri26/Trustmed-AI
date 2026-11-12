from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock

import pytest

from trustmed.agents.specialists import analyze_evidence
from trustmed.orchestration.pipeline import PipelineState, build_pipeline
from trustmed.orchestration.understanding import understand
from trustmed.schemas import EvidenceItem, RetrievalResult
from trustmed.schemas.common import AgentType
from trustmed.terminology.curated import CuratedTerminology

MAP = Path(__file__).resolve().parents[1] / "configs" / "terminology_demo.yaml"


def evidence_result(query, text, **metadata):
    evidence = EvidenceItem(
        evidence_id="evidence",
        chunk_id="chunk",
        document_id="doc",
        passage_text=text,
        source_name="Fixture",
        source_type="authoritative_medical",
        retrieved_at=datetime(2026, 1, 1, tzinfo=UTC),
        url="https://example.test/doc",
    )
    return RetrievalResult(
        query=query,
        chunk_id="chunk",
        rank=1,
        score=1,
        retriever="multi_rrf",
        evidence=evidence,
        metadata=metadata,
    )


@pytest.mark.parametrize(
    ("role", "query", "passage"),
    [
        (AgentType.DRUG, "What is metformin used for?", "Metformin passage."),
        (AgentType.CLINICAL, "Do I have type 2 diabetes?", "Type 2 diabetes overview."),
        (AgentType.LAB, "My A1C is 8.2.", "The HbA1c test is described here."),
    ],
)
def test_specialists_quote_only_relevant_passages(role, query, passage):
    terminology = CuratedTerminology(MAP)
    understood = understand(query, terminology)
    relevant = evidence_result(query, passage)
    unrelated = evidence_result(query, "Unrelated passage.")
    output = analyze_evidence(role, understood, [unrelated, relevant], terminology, {"dense": 2})
    assert output.status == "COMPLETED"
    assert output.evidence[0].url == relevant.evidence.url
    assert output.evidence[0].metadata["retrieval_rank"] == 1
    assert output.observations[0].text == passage
    assert output.observations[0].evidence_ids == ["evidence"]
    assert output.observations[0].source_claim_id is None
    assert output.claims == []
    assert output == analyze_evidence(
        role, understood, [unrelated, relevant], terminology, {"dense": 2}
    )
    missing = analyze_evidence(role, understood, [unrelated], terminology, {})
    assert missing.status == "NO_RELEVANT_EVIDENCE"
    assert missing.observations == []


def test_graph_observation_preserves_existing_claim():
    terminology = CuratedTerminology(MAP)
    understood = understand("What is metformin used for?", terminology)
    text = "Metformin is used to treat type 2 diabetes."
    relation = {
        "predicate": "USED_FOR",
        "claim_id": "claim",
        "supporting_text": text,
        "subject_entity_id": understood.resolved_entities[0].entity_id,
        "object_entity_id": "condition",
    }
    result = evidence_result(understood.raw_query, text, graph_evidence=relation)
    output = analyze_evidence(AgentType.DRUG, understood, [result], terminology, {})
    assert output.observations[0].source_claim_id == "claim"
    assert output.evidence[0].metadata["graph_evidence"] == relation


@pytest.mark.parametrize(
    ("query", "roles"),
    [
        ("What is metformin used for?", ["drug"]),
        ("What are symptoms of type 2 diabetes?", ["clinical"]),
        ("What does A1C measure?", ["lab"]),
        ("Does metformin affect A1C?", ["drug", "lab"]),
        ("What are symptoms of diabetes and what does A1C measure?", ["clinical", "lab"]),
        ("What medications are used for type 2 diabetes?", ["drug", "clinical"]),
        ("Who won the Super Bowl?", []),
        ("Insulin", []),
    ],
)
def test_dispatch_order_and_empty_evidence(query, roles):
    pytest.importorskip("langgraph")
    retriever = Mock()
    retriever.search.return_value = []
    pipeline = build_pipeline(CuratedTerminology(MAP), {"bm25": retriever})
    state = PipelineState.model_validate(pipeline.invoke({"user_query": query, "mode": "bm25"}))
    assert state.specialist_plan == roles
    assert [response.agent for response in state.specialist_responses] == roles
    assert state.specialist_trace == dict.fromkeys(roles, "NO_RELEVANT_EVIDENCE")
    assert state.final_response is None
    retriever.search.assert_called_once()


def test_dispatch_isolates_failures_and_shares_rankings(monkeypatch):
    pytest.importorskip("langgraph")
    query = "Does metformin affect A1C?"
    retriever = Mock()
    retriever.search.return_value = [evidence_result(query, "Metformin and HbA1c.")]
    shared = []

    def specialist(role, understanding, results, terminology, trace):
        shared.append(results)
        if role == AgentType.LAB:
            raise ValueError("private internal detail")
        return analyze_evidence(role, understanding, results, terminology, trace)

    monkeypatch.setattr("trustmed.orchestration.pipeline.analyze_evidence", specialist)
    pipeline = build_pipeline(CuratedTerminology(MAP), {"bm25": retriever})
    state = PipelineState.model_validate(pipeline.invoke({"user_query": query, "mode": "bm25"}))
    assert shared[0] == shared[1]
    assert state.specialist_trace == {"drug": "COMPLETED", "lab": "ERROR"}
    assert state.specialist_responses[1].metadata == {"error_type": "ValueError"}
    assert "private internal detail" not in state.model_dump_json()
