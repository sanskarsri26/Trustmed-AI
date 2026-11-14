"""Score completed pooled development passage judgments with the existing benchmark."""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

from trustmed.evaluation.benchmark_agent import EvaluationAgent, read_records


def score_review(review, baseline, expanded):
    questions = read_records(expanded / "questions.jsonl")
    if any(q["split"] != "dev" for q in questions):
        raise ValueError("Only development questions are accepted")
    labels = {}
    with review.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            key = row["query_id"], row["chunk_id"]
            grade = row["expanded_relevance_label"].strip()
            if key in labels or grade not in {"0", "1", "2"}:
                raise ValueError(f"Missing or invalid pooled relevance label for {key}")
            labels[key] = int(grade)
    predictions, expected_keys = [], set()
    for version, directory in (("baseline", baseline), ("expanded", expanded)):
        for row in read_records(directory / "predictions.jsonl"):
            if row.get("error"):
                raise ValueError("Pooled comparison requires two successful runs")
            ranked = [passage["chunk_id"] for passage in row["evidence"][:5]]
            expected_keys.update((row["question_id"], chunk_id) for chunk_id in ranked)
            predictions.append(
                {
                    **row,
                    "system": f"{version}/{row['system']}",
                    "retrieved_document_ids": ranked,
                }
            )
    if expected_keys != labels.keys():
        raise ValueError("Review rows must match the union of both top-five pools")
    relevant = defaultdict(dict)
    for (query_id, chunk_id), grade in labels.items():
        if grade:
            relevant[query_id][chunk_id] = grade
    eligible = {q["id"] for q in questions if relevant[q["id"]]}
    if not eligible:
        raise ValueError("At least one query needs a positive relevance judgment")
    benchmark_questions = [
        {
            **q,
            "relevant_document_ids": list(relevant[q["id"]]),
            "relevance_grades": relevant[q["id"]],
        }
        for q in questions
        if q["id"] in eligible
    ]
    report = EvaluationAgent((1, 3, 5), 573, 1000).evaluate(
        benchmark_questions, [row for row in predictions if row["question_id"] in eligible]
    )
    report["scope"] = "Pooled development passages. Recall and MRR are bounded to this pool."
    report["excluded_no_positive_judgment"] = sorted(
        q["id"] for q in questions if q["id"] not in eligible
    )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("review", "baseline", "expanded", "output"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    args = parser.parse_args()
    try:
        report = score_review(args.review, args.baseline, args.expanded)
        with args.output.open("x", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
