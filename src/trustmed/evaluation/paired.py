"""Paired retrieval differences on the same judged questions."""

import random
import statistics
from itertools import combinations


def paired_retrieval_deltas(questions, report, metrics, *, seed=573, samples=1000):
    """Return system A minus system B with paired percentile bootstrap intervals.

    A failed or missing retrieval output contributes zero to an all-query metric.
    Metrics absent for every question in either system are left unscored.
    """
    if samples < 0:
        raise ValueError("samples must be nonnegative")
    judged = {}
    for question in questions:
        if question.get("relevant_document_ids") is not None:
            judged.setdefault((question["dataset"], question["split"]), []).append(question["id"])
    rows = {(row["system"], row["question_id"]): row["metrics"] for row in report["per_question"]}
    output = []
    for (dataset, split), ids in sorted(judged.items()):
        systems = sorted(
            group["system"]
            for group in report["groups"]
            if group["dataset"] == dataset and group["split"] == split
        )
        for system_a, system_b in combinations(systems, 2):
            for metric in metrics:
                left = [rows[(system_a, key)].get(metric) for key in ids]
                right = [rows[(system_b, key)].get(metric) for key in ids]
                if all(value is None for value in left) or all(value is None for value in right):
                    continue
                differences = [(a or 0.0) - (b or 0.0) for a, b in zip(left, right)]
                interval = None
                if samples and len(differences) > 1:
                    rng = random.Random(seed)
                    means = sorted(
                        statistics.mean(rng.choices(differences, k=len(differences)))
                        for _ in range(samples)
                    )
                    interval = [
                        means[int((samples - 1) * 0.025)],
                        means[int((samples - 1) * 0.975)],
                    ]
                output.append(
                    {
                        "dataset": dataset,
                        "split": split,
                        "system_a": system_a,
                        "system_b": system_b,
                        "metric": metric,
                        "delta_a_minus_b": statistics.mean(differences),
                        "ci95": interval,
                        "n": len(ids),
                    }
                )
    return output
