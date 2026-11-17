from pathlib import Path
from unittest.mock import Mock

import pytest

from trustmed.orchestration.pipeline import PipelineState, build_pipeline
from trustmed.orchestration.understanding import understand
from trustmed.retrieval.fusion import fuse_rankings
from trustmed.retrieval.hybrid import HybridRetriever
from trustmed.schemas import RetrievalResult
from trustmed.terminology.curated import CuratedTerminology

MAPPING = Path(__file__).resolve().parents[1] / "configs" / "terminology_demo.yaml"


def hit(chunk, score=1000, **metadata):
    return RetrievalResult(
        query="Metformin",
        chunk_id=chunk,
        score=score,
        rank=1,
        retriever="fixture",
        metadata=metadata,
    )


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("What are metformin side effects?", ["DRUG_INFORMATION"]),
        ("What are symptoms of type 2 diabetes?", ["SYMPTOM_OR_CONDITION"]),
        ("What does A1C mean?", ["LAB_OR_TEST"]),
        ("Does metformin affect HbA1c?", ["DRUG_INFORMATION", "LAB_OR_TEST", "MIXED_MEDICAL"]),
        ("insulin", ["UNKNOWN"]),
        ("hello", ["UNKNOWN"]),
    ],
)
def test_intent(query, expected):
    result = understand(query, CuratedTerminology(MAPPING))
    assert result.intent_labels == expected
    if expected == ["UNKNOWN"]:
        assert not result.resolved_entities
        assert not result.agent_candidates


def test_fusion_preserves_baseline_ranks_and_graph_provenance():
    bm25, dense = Mock(), Mock()
    chunks = [Mock(chunk_id=ident) for ident in ("a", "b", "c")]
    bm25.chunks = dense.chunks = chunks
    bm25.search.return_value = [hit("b"), hit("a")]
    dense.search.return_value = [hit("a"), hit("c")]
    rankings = {"bm25": bm25.search.return_value, "dense": dense.search.return_value, "graph": []}
    baseline = HybridRetriever(bm25, dense).search("Metformin", top_k=3)
    fused = fuse_rankings("Metformin", rankings, top_k=3)
    assert [(r.chunk_id, r.score) for r in fused] == [(r.chunk_id, r.score) for r in baseline]
    rankings["graph"] = [hit("c", score=-10000, claim_id="claim"), hit("c", claim_id="other")]
    first, second = fuse_rankings("Metformin", rankings, top_k=2)
    assert [first.chunk_id, second.chunk_id] == ["a", "c"]
    assert second.metadata["component_ranks"] == {"dense": 2, "graph": 1}
    assert second.metadata["graph_evidence"]["claim_id"] == "claim"
    assert second.metadata["retrieval_methods"] == ["dense", "graph"]


def test_pipeline_routes_and_finishes_without_specialist_execution():
    pytest.importorskip("langgraph")
    bm25, dense, graph, hybrid = (Mock() for _ in range(4))
    hybrid.chunks = [Mock()]
    bm25.search.return_value = [hit("a")]
    dense.search.return_value = []
    graph.search.return_value = [hit("a", claim_id="claim")]
    hybrid.search.return_value = []
    pipeline = build_pipeline(
        CuratedTerminology(MAPPING),
        {"bm25": bm25, "dense": dense, "graph": graph, "hybrid": hybrid},
    )
    result = PipelineState.model_validate(pipeline.invoke({"user_query": "Metformin and A1C"}))
    assert result.selected_agents == ["drug", "lab"]
    assert result.retrieval_trace == {"bm25": 1, "dense": 0, "graph": 1}
    assert result.final_results[0].metadata["graph_evidence"]["claim_id"] == "claim"
    assert result.final_response is None
    unknown = PipelineState.model_validate(pipeline.invoke({"user_query": "Hello"}))
    assert unknown.retrieval_plan == ["hybrid"]
    assert unknown.evidence == unknown.final_results == []
    graph.search.assert_called_once()


def test_fused_graph_outage_is_distinct_from_a_successful_empty_search():
    from neo4j.exceptions import ServiceUnavailable

    bm25, dense, graph = (Mock() for _ in range(3))
    bm25.search.return_value = [hit("a")]
    dense.search.return_value = [hit("b")]
    graph.search.return_value = []
    pipeline = build_pipeline(
        CuratedTerminology(MAPPING), {"bm25": bm25, "dense": dense, "graph": graph}
    )
    request = {"user_query": "What is metformin used for?"}
    empty = pipeline.invoke(request)
    assert empty["retrieval_status"]["graph"] == "completed"
    assert empty["retrieval_trace"]["graph"] == 0

    graph.search.side_effect = ServiceUnavailable()
    outage = pipeline.invoke(request)
    assert outage["retrieval_status"]["graph"] == "unavailable"
    assert "graph" not in outage["retrieval_trace"]
    assert outage["final_results"] == empty["final_results"]


def test_diagnosis_retrieval_uses_curated_alias_for_canonical_condition_name():
    bm25, dense = (Mock() for _ in range(2))
    bm25.search.return_value = dense.search.return_value = []
    pipeline = build_pipeline(CuratedTerminology(MAPPING), {"bm25": bm25, "dense": dense})
    query = "How is Diabetes Mellitus, Type 2 diagnosed?"
    result = pipeline.invoke({"user_query": query})
    assert result["resolved_query"] == query
    assert result["retrieval_query"] == "How is type 2 diabetes diagnosed?"
    for retriever in (bm25, dense):
        assert retriever.search.call_args.args[0] == result["retrieval_query"]
