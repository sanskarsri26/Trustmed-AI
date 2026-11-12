"""Search evidence-backed graph relations."""

import argparse
import json
from pathlib import Path

import yaml

from trustmed.db.session import session_factory
from trustmed.knowledge_graph.neo4j_projection import connect, database
from trustmed.retrieval.graph import GraphRetriever


def graph_search(query, top_k, mapping):
    concepts = yaml.safe_load(mapping.read_text(encoding="utf-8-sig"))["concepts"]
    aliases = {(row["system"], str(row["id"])): row["aliases"] for row in concepts}
    with connect() as driver, session_factory()() as session:
        retriever = GraphRetriever(driver, database(), session, aliases)
        results = retriever.search(query, top_k)
        if results:
            return {"results": [result.model_dump(mode="json") for result in results]}
        reason = "no_supported_relationship" if retriever.resolve(query) else "no_resolved_concept"
        return {"results": [], "reason": reason}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", required=True)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--mapping", type=Path, default=Path("configs/terminology_demo.yaml"))
    args = parser.parse_args()
    print(json.dumps(graph_search(args.query, args.top_k, args.mapping), indent=2))


if __name__ == "__main__":
    main()
