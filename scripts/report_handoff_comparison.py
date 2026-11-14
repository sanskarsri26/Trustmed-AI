"""Reproduce pooled 13-versus-59-document passage results and crowding diagnostics."""

import argparse
import csv
import json
from pathlib import Path

from trustmed.evaluation.benchmark_agent import read_records
from trustmed.evaluation.final_metrics import matched_deltas, pool_coverage
from trustmed.evaluation.final_report import build_report


def compare_handoff(bundle):
    review = bundle / "evaluation/review/expanded_relevance_dev.csv"
    grades = {}
    with review.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            key = row["query_id"], row["chunk_id"]
            label = row["expanded_relevance_label"]
            if key in grades or label not in {"0", "1", "2"}:
                raise ValueError("duplicate or incomplete passage judgments")
            grades[key] = int(label)
    predictions, rankings = [], []
    for version, name in [("baseline", "baseline"), ("expanded", "successor")]:
        corpus_path = (
            bundle / "evaluation/baseline/corpus/chunks.jsonl"
            if version == "baseline"
            else bundle / "corpus/authoritative-v2-next/chunks.jsonl"
        )
        chunks = {c["chunk_id"]: c for c in read_records(corpus_path)}
        for row in read_records(bundle / f"evaluation/runs/{name}/predictions.jsonl"):
            evidence = []
            for hit in row["evidence"][:5]:
                chunk = chunks[hit["chunk_id"]]
                evidence.append({**chunk, "passage_text": chunk["text"]})
            rankings.append(
                {"question_id": row["question_id"], "ranked": [e["chunk_id"] for e in evidence]}
            )
            predictions.append(
                {
                    **row,
                    "system": f"{version}/{row['system']}",
                    "evidence": evidence,
                    "review": {
                        "reviewer": "historical handoff internal review",
                        "method": "internal_human",
                    },
                }
            )
    coverage = pool_coverage(rankings, grades)
    if coverage["missing"] or coverage["extra"]:
        raise ValueError("judgments do not match the complete top-five pool")
    questions = [
        {
            **q,
            "passage_grades": {
                chunk: grade for (query, chunk), grade in grades.items() if query == q["id"]
            },
        }
        for q in read_records(bundle / "evaluation/runs/successor/questions.jsonl")
    ]
    systems = sorted({row["system"] for row in predictions})
    report = build_report(questions, predictions, systems)
    report["pool_coverage"] = coverage
    report["scope"] = "Historical internal development review; recall is pooled, not corpus-wide."
    metrics = {
        system: {
            row["question_id"]: row["reviewed"]["passages"]
            for row in report["per_question"]
            if row["system"] == system
        }
        for system in systems
    }
    report["paired_corpus_deltas"] = {}
    for system in sorted({name.split("/")[1] for name in systems}):
        report["paired_corpus_deltas"][system] = {
            metric: matched_deltas(
                {q: values[metric] for q, values in metrics[f"baseline/{system}"].items()},
                {q: values[metric] for q, values in metrics[f"expanded/{system}"].items()},
            )
            for metric in (
                "precision",
                "recall_pooled",
                "f1_pooled",
                "ndcg",
                "reciprocal_rank_observed",
            )
        }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = compare_handoff(args.bundle)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, allow_nan=False)
        handle.write("\n")


if __name__ == "__main__":
    main()
