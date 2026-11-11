"""Inspect a canonical entity and its supported relationships."""

import argparse
import json

from trustmed.knowledge_graph.neo4j_projection import connect, inspect_entity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entity", required=True)
    args = parser.parse_args()
    with connect() as driver:
        records = inspect_entity(driver, args.entity)
        print(json.dumps([record.data() for record in records], indent=2))


if __name__ == "__main__":
    main()
