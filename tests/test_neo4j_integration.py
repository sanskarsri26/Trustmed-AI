"""Opt-in Neo4j integration with isolated fixture IDs."""

import os
from uuid import uuid4

import pytest

pytest.importorskip("sqlalchemy")

from trustmed.knowledge_graph.neo4j_projection import connect, database, inspect_entity, sync


@pytest.mark.neo4j_integration
def test_live_projection_is_idempotent_and_traceable():
    if os.getenv("TRUSTMED_TEST_NEO4J") != "1":
        pytest.skip("Set TRUSTMED_TEST_NEO4J=1 for live Neo4j validation")
    pytest.importorskip("neo4j")
    prefix = "test-" + uuid4().hex
    subject, target, chunk, document = (prefix + suffix for suffix in ("s", "t", "c", "d"))
    nodes = [
        {"entity_id": subject, "entity_type": "TreatmentOrIntervention", "canonical_name": subject},
        {"entity_id": target, "entity_type": "MedicalCondition", "canonical_name": target},
    ]
    provenance = [
        {
            "entity_id": entity,
            "chunk_id": chunk,
            "document_id": document,
            "normalization_id": entity,
            "title": "Fixture source",
            "url": "https://example.test",
        }
        for entity in (subject, target)
    ]
    edges = [
        {
            "claim_id": prefix,
            "subject_id": subject,
            "target_id": target,
            "relationship": "USED_FOR",
            "chunk_id": chunk,
            "start_char": 0,
            "end_char": 15,
            "polarity": "positive",
        }
    ]
    with connect() as driver:
        try:
            sync(driver, (nodes, provenance, edges))
            sync(driver, (nodes, provenance, edges))
            (record,) = inspect_entity(driver, subject)
            assert record["relation"] == "USED_FOR"
            assert record["evidence"]["claim_id"] == prefix
            assert record["evidence"]["chunk_id"] == chunk
            assert record["source"]["document_id"] == document
            assert record["mentions"][0]["title"] == "Fixture source"
        finally:
            driver.execute_query(
                "MATCH (n) WHERE n.entity_id IN $entities OR n.chunk_id = $chunk "
                "OR n.document_id = $document DETACH DELETE n",
                entities=[subject, target],
                chunk=chunk,
                document=document,
                database_=database(),
            )
