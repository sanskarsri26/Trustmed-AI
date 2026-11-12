"""Graph retrieval contract and provenance checks without live services."""

from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

pytest.importorskip("sqlalchemy")

from trustmed.retrieval.graph import EDGES, GraphRetriever


@pytest.mark.parametrize(
    ("query", "direction"),
    [
        ("What is metformin used for?", "outgoing"),
        ("What drugs are used for type 2 diabetes?", "incoming"),
    ],
)
def test_graph_retrieval_requires_a_canonical_span(query, direction):
    graph = Mock()
    edge = {
        "subject": "drug",
        "object": "condition",
        "subject_name": "Metformin",
        "object_name": "Diabetes Mellitus, Type 2",
        "predicate": "USED_FOR",
        "claim_id": "claim",
        "chunk_id": "chunk",
        "document_id": "document",
    }
    graph.execute_query.side_effect = [
        SimpleNamespace(
            records=[
                {"id": "drug", "name": "Metformin", "system": "RxNorm", "code": "6809"},
                {
                    "id": "condition",
                    "name": edge["object_name"],
                    "system": "MeSH",
                    "code": "D003924",
                },
            ]
        ),
        SimpleNamespace(records=[dict(edge, claim_id="absent"), edge, edge]),
    ]
    claim = {
        "subject_id": "drug",
        "target_id": "condition",
        "relationship": "USED_FOR",
        "chunk_id": "chunk",
        "start_char": 0,
        "end_char": 8,
        "sentence": "Evidence",
    }
    session = Mock()
    session.execute.return_value.mappings.return_value.one_or_none.side_effect = [None, claim]
    retriever = GraphRetriever(graph, "neo4j", session, {("MeSH", "D003924"): ["type 2 diabetes"]})
    retriever.repository = Mock()
    retriever.repository.get_chunk.return_value = SimpleNamespace(
        chunk_id="chunk",
        document_id="document",
        source_name="Example",
        source_type="authoritative_medical",
        evidence_kind=None,
        text="Evidence.",
        title="Fixture",
        url="https://example.test/source",
        published_at=None,
        retrieved_at=datetime.now(UTC),
        metadata={},
    )
    (result,) = retriever.search(query, top_k=2)
    assert result.metadata["direction"] == direction
    assert result.metadata["supporting_text"] == "Evidence"
    assert result.evidence.document_id == "document"
    assert result.score == result.metadata["graph_score"]
    assert graph.execute_query.call_args.args == (EDGES,)
    assert graph.execute_query.call_args.kwargs["database_"] == "neo4j"
    assert query not in EDGES


def test_unresolved_query_stops_before_traversal():
    driver = Mock()
    driver.execute_query.return_value.records = []
    retriever = GraphRetriever(driver, "neo4j", Mock())
    assert retriever.search("unknown query") == []
    driver.execute_query.assert_called_once()
    with pytest.raises(ValueError, match="top_k"):
        retriever.search("unknown query", 0)
