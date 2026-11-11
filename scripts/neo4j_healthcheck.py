"""Check connectivity and count Neo4j knowledge records."""

import json

from trustmed.knowledge_graph.neo4j_projection import connect, health


def main():
    with connect() as driver:
        print(json.dumps(health(driver), indent=2))


if __name__ == "__main__":
    main()
