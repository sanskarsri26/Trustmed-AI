"""Check two blinded passage reviews, prepare adjudication, and score consensus labels."""

import argparse
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from trustmed.evaluation.benchmark_agent import read_records, write_records

SYSTEMS = ("bm25", "dense", "hybrid")
METRICS = ("precision@5", "pooled_recall@5", "reciprocal_rank_observed")


def reviewed(rows, expected, reviewer):
    by_id = {}
    for row in rows:
        key = row.get("case_id")
        if key in by_id or key not in expected:
            raise ValueError(f"{reviewer}: duplicate or unknown case_id")
        label = row.get("relevance")
        if type(label) is not int or label not in (0, 1, 2):
            raise ValueError(f"{reviewer}: every relevance must be 0, 1, or 2")
        by_id[key] = label
    if set(by_id) != expected:
        raise ValueError(f"{reviewer}: review must cover every pooled case")
    return by_id


def agreement(left, right):
    keys = set(left)
    observed = sum(left[key] == right[key] for key in keys) / len(keys)
    lcounts, rcounts = Counter(left.values()), Counter(right.values())
    expected = sum(lcounts[value] * rcounts[value] for value in (0, 1, 2)) / len(keys) ** 2
    return {
        "n": len(keys),
        "exact_agreement": observed,
        "cohen_kappa": (observed - expected) / (1 - expected) if expected < 1 else None,
        "disagreements": sum(left[key] != right[key] for key in keys),
    }


def interval(values, seed, samples):
    if len(values) < 2 or samples == 0:
        return None
    rng = random.Random(seed)
    estimates = sorted(mean(rng.choices(values, k=len(values))) for _ in range(samples))
    return [
        estimates[int((samples - 1) * 0.025)],
        estimates[int((samples - 1) * 0.975)],
    ]


def scores_for(ranking, labels, relevant):
    top = ranking[:5]
    hits = [chunk_id for chunk_id in top if labels.get(chunk_id, 0) > 0]
    return {
        "precision@5": len(hits) / 5,
        "pooled_recall@5": len(hits) / len(relevant),
        "reciprocal_rank_observed": next(
            (1 / rank for rank, chunk_id in enumerate(ranking[:10], 1) if chunk_id in relevant),
            0.0,
        ),
    }


def score(pool, rankings, consensus, seed, samples):
    by_question = defaultdict(dict)
    for row in pool:
        by_question[row["question_id"]][row["chunk_id"]] = consensus[row["case_id"]]
    cases = []
    unjudged = []
    for record in rankings:
        question_id = record["question_id"]
        labels = by_question[question_id]
        relevant = {key for key, value in labels.items() if value > 0}
        if not relevant:
            unjudged.append(question_id)
            continue
        descriptor = next(row for row in pool if row["question_id"] == question_id)
        for system in SYSTEMS:
            ranking = record["systems"][system]
            if len(ranking) != len(set(ranking)) or any(key not in labels for key in ranking):
                raise ValueError("ranking includes duplicate or unjudged chunks")
            cases.append(
                {
                    "question_id": question_id,
                    "route": descriptor["route"],
                    "split": descriptor["split"],
                    "system": system,
                    "metrics": scores_for(ranking, labels, relevant),
                }
            )
    groups = []
    comparisons = []
    for split in ("dev", "test"):
        for route in ("all", "clinical", "drug", "lab"):
            subset = [
                row
                for row in cases
                if row["split"] == split and (route == "all" or row["route"] == route)
            ]
            if not subset:
                continue
            ids = sorted({row["question_id"] for row in subset})
            by_key = {(row["system"], row["question_id"]): row["metrics"] for row in subset}
            for system in SYSTEMS:
                groups.append(
                    {
                        "split": split,
                        "route": route,
                        "system": system,
                        "n": len(ids),
                        "metrics": {
                            metric: {
                                "value": mean(by_key[(system, key)][metric] for key in ids),
                                "ci95": interval(
                                    [by_key[(system, key)][metric] for key in ids], seed, samples
                                ),
                            }
                            for metric in METRICS
                        },
                    }
                )
            for left, right in (("bm25", "dense"), ("bm25", "hybrid"), ("dense", "hybrid")):
                for metric in METRICS:
                    differences = [
                        by_key[(left, key)][metric] - by_key[(right, key)][metric] for key in ids
                    ]
                    comparisons.append(
                        {
                            "split": split,
                            "route": route,
                            "system_a": left,
                            "system_b": right,
                            "metric": metric,
                            "delta_a_minus_b": mean(differences),
                            "ci95": interval(differences, seed, samples),
                            "n": len(ids),
                        }
                    )
    return {
        "groups": groups,
        "paired_deltas": comparisons,
        "per_question": cases,
        "no_positive_judgment": unjudged,
    }


def run(args):
    if args.output.exists():
        raise ValueError("output directory already exists")
    if args.reviewer_1.resolve() == args.reviewer_2.resolve():
        raise ValueError("reviewers must use separate files")
    pool = read_records(args.run / "pool.jsonl")
    rankings = read_records(args.run / "rankings.jsonl")
    if not pool or len(rankings) != 120:
        raise ValueError("run must contain a complete 120-question pool")
    expected = {row["case_id"] for row in pool}
    if len(expected) != len(pool):
        raise ValueError("duplicate pooled case IDs")
    first = reviewed(read_records(args.reviewer_1), expected, "reviewer 1")
    second = reviewed(read_records(args.reviewer_2), expected, "reviewer 2")
    disagreement_ids = {key for key in expected if first[key] != second[key]}
    report = {"reviewer_agreement": agreement(first, second), "status": "needs_adjudication"}
    args.output.mkdir(parents=True)
    if disagreement_ids and args.adjudication is None:
        write_records(
            [
                {
                    "case_id": row["case_id"],
                    "question": row["question"],
                    "passage": row["passage"],
                    "reviewer_1": first[row["case_id"]],
                    "reviewer_2": second[row["case_id"]],
                    "relevance": None,
                }
                for row in pool
                if row["case_id"] in disagreement_ids
            ],
            args.output / "adjudication.template.jsonl",
        )
    else:
        adjudicated = {}
        if args.adjudication is not None:
            for row in read_records(args.adjudication):
                key, label = row.get("case_id"), row.get("relevance")
                if (
                    key in adjudicated
                    or key not in disagreement_ids
                    or type(label) is not int
                    or label not in (0, 1, 2)
                ):
                    raise ValueError(
                        "adjudication must label each disagreement once with 0, 1, or 2"
                    )
                adjudicated[key] = label
        if set(adjudicated) != disagreement_ids:
            raise ValueError("adjudication does not cover every disagreement")
        consensus = {key: adjudicated.get(key, first[key]) for key in expected}
        report.update(score(pool, rankings, consensus, args.seed, args.bootstrap_samples))
        report["status"] = "scored"
        write_records(
            [{"case_id": key, "relevance": consensus[key]} for key in sorted(expected)],
            args.output / "consensus.jsonl",
        )
    (args.output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report["status"], report["reviewer_agreement"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--reviewer-1", type=Path, required=True)
    parser.add_argument("--reviewer-2", type=Path, required=True)
    parser.add_argument("--adjudication", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=573)
    parser.add_argument("--bootstrap-samples", type=int, default=500)
    args = parser.parse_args()
    try:
        run(args)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
