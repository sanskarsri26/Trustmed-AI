"""Exercise controlled pipeline degradation without stopping the user's running services."""

import argparse
import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

from neo4j.exceptions import ServiceUnavailable

from trustmed.orchestration.pipeline import build_pipeline
from trustmed.terminology.curated import CuratedTerminology


def run_faults(bundle):
    terms = CuratedTerminology(Path("configs/terminology_demo.yaml"))
    clinical, graph = Mock(), Mock()
    clinical.search.return_value = []
    clinical.chunks = [object()]
    graph.search.side_effect = ServiceUnavailable("Injected graph failure")
    pipeline = build_pipeline(
        terms, {"bm25": clinical, "dense": clinical, "hybrid": clinical, "graph": graph}
    )
    result = pipeline.invoke({"user_query": "What does A1C measure?", "mode": "fused"})
    records = [
        {
            "scenario": "neo4j_search_unavailable",
            "graceful": any("Graph unavailable" in text for text in result["warnings"]),
            "observation": "Fused retrieval continued with BM25 and Dense.",
        }
    ]
    base = [
        sys.executable,
        "-m",
        "scripts.run_query_pipeline",
        "--query",
        "What does A1C measure?",
        "--chunks",
        str(bundle / "corpus/authoritative-v2-next/chunks.jsonl"),
        "--embeddings",
        ".local/intentionally-missing-embeddings",
    ]
    result = subprocess.run(base + ["--mode", "dense"], capture_output=True, text=True)
    try:
        error = json.loads(result.stderr)
    except ValueError:
        error = {}
    records.append(
        {
            "scenario": "embedding_artifact_missing",
            "graceful": result.returncode != 0
            and error.get("error_code") == "EMBEDDINGS_UNAVAILABLE",
            "error_code": error.get("error_code"),
        }
    )
    result = subprocess.run(base + ["--mode", "bm25"], capture_output=True, text=True)
    records.append(
        {
            "scenario": "explicit_bm25_fallback",
            "graceful": result.returncode == 0,
            "observation": "Explicit BM25 used the chunk snapshot without a vector artifact.",
        }
    )
    from unittest.mock import patch

    import requests

    from trustmed.orchestration.grounding import GenerationError
    from trustmed.orchestration.voyager import VoyagerGroundedGenerator, VoyagerSettings

    with patch("trustmed.orchestration.voyager.requests.Session") as session:
        session.return_value.__enter__.return_value.request.side_effect = requests.ConnectionError(
            "Injected transport outage"
        )
        try:
            VoyagerGroundedGenerator(VoyagerSettings(max_retries=0, timeout_seconds=1))
        except GenerationError as exc:
            safe = "connection failed" in str(exc).lower() and "Injected" not in str(exc)
        else:
            safe = False
    records.append(
        {
            "scenario": "voyager_unavailable",
            "graceful": safe,
            "observation": "Provider discovery raised a sanitized GenerationError.",
        }
    )
    from scripts.run_final_benchmark import capture

    row = capture(lambda _: "malformed", {"id": "q", "question": "Query?"}, "fault")
    records.append(
        {
            "scenario": "malformed_adapter_output",
            "graceful": row.get("error") == "ValueError",
            "observation": "Failed case retained with class-only error and latency.",
        }
    )
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, default=Path("TrustMedAI-Sanskar-Handoff"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    records = run_faults(args.bundle)
    with args.output.open("x") as handle:
        json.dump(
            {
                "scope": "Controlled engineering fault injections, not clinical judgments",
                "cases": records,
            },
            handle,
            indent=2,
        )
        handle.write("\n")
    raise SystemExit(int(any(not r["graceful"] for r in records)))


if __name__ == "__main__":
    main()
