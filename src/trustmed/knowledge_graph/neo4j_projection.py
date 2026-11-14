"""Project PostgreSQL knowledge records to Neo4j with stable provenance IDs."""

import os

from sqlalchemy import select

from trustmed.db.knowledge import claims, entities, mentions, normalizations
from trustmed.db.models import chunks, documents
from trustmed.schemas.claim import Relationship
from trustmed.schemas.entity import EntityType

CONSTRAINTS = {
    "MedicalEntity": "entity_id",
    "TrustMedChunk": "chunk_id",
    "TrustMedDocument": "document_id",
}


def connect():
    from neo4j import GraphDatabase

    password = os.getenv("TRUSTMED_NEO4J_PASSWORD")
    if not password:
        raise ValueError("Set TRUSTMED_NEO4J_PASSWORD locally.")
    return GraphDatabase.driver(
        os.getenv("TRUSTMED_NEO4J_URI", "bolt://127.0.0.1:7687"),
        auth=(os.getenv("TRUSTMED_NEO4J_USER", "neo4j"), password),
        connection_timeout=5,
        connection_acquisition_timeout=10,
        max_transaction_retry_time=5,
    )


def database():
    return os.getenv("TRUSTMED_NEO4J_DATABASE", "neo4j")


def project(tx, concepts, provenance, relations):
    for kind in EntityType:
        rows = [row for row in concepts if row["entity_type"] == kind]
        tx.run(
            f"UNWIND $rows AS row MERGE (e:MedicalEntity {{entity_id: row.entity_id}}) "
            f"SET e:{kind.value}, e += row",
            rows=rows,
        ).consume()
    tx.run(
        "UNWIND $rows AS row "
        "MATCH (e:MedicalEntity {entity_id: row.entity_id}) "
        "MERGE (c:TrustMedChunk {chunk_id: row.chunk_id}) "
        "MERGE (d:TrustMedDocument {document_id: row.document_id}) "
        "SET d.title = row.title, d.url = row.url "
        "MERGE (c)-[:FROM_DOCUMENT]->(d) "
        "MERGE (e)-[r:MENTIONED_IN {normalization_id: row.normalization_id}]->(c) "
        "SET r.mention_id = row.mention_id",
        rows=provenance,
    ).consume()
    for predicate in (Relationship.USED_FOR, Relationship.ASSESSES, Relationship.HAS_FINDING):
        rows = [row for row in relations if row["relationship"] == predicate]
        tx.run(
            "UNWIND $rows AS row "
            "MATCH (s:MedicalEntity {entity_id: row.subject_id}), "
            "(o:MedicalEntity {entity_id: row.target_id}), "
            "(c:TrustMedChunk {chunk_id: row.chunk_id}) "
            f"MERGE (s)-[r:{predicate.value} {{claim_id: row.claim_id}}]->(o) "
            "SET r.chunk_id = c.chunk_id, r.start_char = row.start_char, "
            "r.end_char = row.end_char, r.polarity = row.polarity",
            rows=rows,
        ).consume()


def snapshot(session):
    concept_rows = []
    for row in session.execute(select(entities)).mappings():
        concept = {k: v for k, v in row.items() if k != "details"}
        concept["snomedct_us"] = row["details"].get("snomedct_us", [])
        concept_rows.append(concept)
    statement = (
        select(
            normalizations.c.entity_id,
            normalizations.c.normalization_id,
            mentions.c.mention_id,
            mentions.c.chunk_id,
            documents.c.document_id,
            documents.c.title,
            documents.c.url,
        )
        .select_from(normalizations.join(mentions).join(chunks).join(documents))
        .where(normalizations.c.status == "MATCHED")
    )
    provenance = [dict(row) for row in session.execute(statement).mappings()]
    relation_rows = [dict(row) for row in session.execute(select(claims)).mappings()]
    return concept_rows, provenance, relation_rows


def sync(driver, graph_snapshot):
    for label, prop in CONSTRAINTS.items():
        driver.execute_query(
            f"CREATE CONSTRAINT trustmed_{prop} IF NOT EXISTS "
            f"FOR (n:{label}) REQUIRE n.{prop} IS UNIQUE",
            database_=database(),
        )
    with driver.session(database=database()) as session:
        session.execute_write(project, *graph_snapshot)


def inspect_entity(driver, name):
    return driver.execute_query(
        "MATCH (e:MedicalEntity) WHERE toLower(e.canonical_name) = toLower($name) "
        "OPTIONAL MATCH (e)-[r:USED_FOR|ASSESSES|HAS_FINDING]-(neighbor:MedicalEntity) "
        "OPTIONAL MATCH (c:TrustMedChunk {chunk_id: r.chunk_id})-[:FROM_DOCUMENT]->(d) "
        "CALL (e) { "
        "OPTIONAL MATCH (e)-[:MENTIONED_IN]->(m:TrustMedChunk)-[:FROM_DOCUMENT]->(s) "
        "RETURN collect(DISTINCT {chunk_id: m.chunk_id, title: s.title, url: s.url}) AS mentions "
        "} "
        "RETURN properties(e) AS entity, type(r) AS relation, "
        "properties(r) AS evidence, properties(neighbor) AS neighbor, properties(d) AS source, "
        "mentions",
        name=name,
        database_=database(),
    ).records


def health(driver):
    driver.verify_connectivity()
    nodes = {
        label: driver.execute_query(
            f"MATCH (n:{label}) RETURN count(n) AS total", database_=database()
        ).records[0]["total"]
        for label in CONSTRAINTS
    }
    records = driver.execute_query(
        "MATCH (:MedicalEntity|TrustMedChunk)-[r]->() "
        "RETURN type(r) AS kind, count(r) AS total ORDER BY kind",
        database_=database(),
    ).records
    return {
        "reachable": True,
        "database": database(),
        "nodes": nodes,
        "relationships": {row["kind"]: row["total"] for row in records},
    }
