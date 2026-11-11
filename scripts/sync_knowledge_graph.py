"""Synchronize the Neo4j graph from PostgreSQL."""

from trustmed.db.session import session_factory
from trustmed.knowledge_graph.neo4j_projection import connect, snapshot, sync


def main():
    with session_factory()() as session:
        records = snapshot(session)
    with connect() as driver:
        sync(driver, records)


if __name__ == "__main__":
    main()
