"""Export unlabeled claim reviews from verified frozen development audits."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from trustmed.evaluation.benchmark_agent import read_records
from trustmed.evaluation.releases import verify_release
from trustmed.trustscore.scoring import RUBRIC

FACTORS = tuple(RUBRIC["weights"])
FIELDS = (
    "split",
    "query_id",
    "query",
    "claim_id",
    "claim_text",
    "evidence_ids",
    "evidence_text",
    "source_name",
    "source_url",
    "verification_state",
    "raw_z",
    *FACTORS,
    "support_label",
    "reviewer_notes",
)


def claim_rows(audits, release, questions):
    expected = {row.id: row.question for row in questions if row.split == "dev"}
    seen = set()
    for audit in audits:
        query_id = audit["query_id"]
        if (
            query_id in seen
            or query_id not in expected
            or audit["query"] != expected[query_id]
            or audit["split"] != "dev"
            or audit["evaluation_release"] != release["eval_version"]
        ):
            raise ValueError("Audit does not match the frozen development release")
        seen.add(query_id)
        evidence = {
            row["evidence_id"]: row["passage"]
            for row in audit["evidence_sent"]
            if row["evidence_id"].startswith("E")
            and row["passage"]["source_type"] == "authoritative_medical"
        }
        outcomes = audit["removed_or_repaired_claims"] + audit["verified_claims"]
        for score_key, stage in (("initial_trust_score", "initial"), ("trust_score", "final")):
            for score in audit[score_key]["claim_scores"]:
                identifier = score["claim_id"]
                matches = [
                    row
                    for row in outcomes
                    if row["claim"]["claim_id"] == identifier
                    and all(row[key] == score[key] for key in ("contradictory_evidence_ids",))
                    and row["verified_evidence_ids"] == score["supporting_evidence_ids"]
                ]
                if not matches:
                    raise ValueError(f"Missing claim provenance for {query_id}/{identifier}")
                result = matches[0] if stage == "initial" else matches[-1]
                claim = result["claim"]
                ids = claim["evidence_ids"]
                yield {
                    "split": "development",
                    "query_id": query_id,
                    "query": audit["query"],
                    "claim_id": identifier,
                    "claim_text": claim["text"],
                    "evidence_ids": json.dumps(ids),
                    "evidence_text": json.dumps(
                        {key: evidence[key]["passage_text"] for key in ids if key in evidence},
                        ensure_ascii=False,
                    ),
                    "source_name": json.dumps(
                        {key: evidence[key]["source_name"] for key in ids if key in evidence}
                    ),
                    "source_url": json.dumps(
                        {key: evidence[key]["url"] for key in ids if key in evidence}
                    ),
                    "verification_state": result["state"],
                    "raw_z": score["raw_z"],
                    **score["factors"],
                }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", type=Path, required=True)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    release, questions = verify_release(args.release)
    audits = read_records(args.audit)
    rows = []
    seen = set()
    ids = Counter()
    for row in claim_rows(audits, release, questions):
        key = (row["query_id"], row["claim_id"])
        identity = (*key, row["claim_text"], row["evidence_ids"], row["raw_z"])
        if identity in seen:
            continue
        seen.add(identity)
        ids[key] += 1
        if ids[key] > 1:
            row["claim_id"] += f"-revision-{ids[key]}"
        rows.append(row)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(
        json.dumps(
            {
                "queries": len(audits),
                "claims": len(rows),
                "verifier_states": Counter(row["verification_state"] for row in rows),
            }
        )
    )


if __name__ == "__main__":
    main()
