"""Question-clustered research summaries over explicitly model-assisted judgments."""

import random
from itertools import combinations
from statistics import mean

from trustmed.evaluation import final_metrics as m


def mean_interval(values, *, seed=573, samples=2000):
    values = list(values)
    if not values:
        return {"n": 0, "mean": None, "ci95": None}
    rng = random.Random(seed)
    draws = (
        sorted(mean(rng.choices(values, k=len(values))) for _ in range(samples))
        if len(values) > 1
        else []
    )
    return {
        "n": len(values),
        "mean": mean(values),
        "ci95": [draws[int((samples - 1) * 0.025)], draws[int((samples - 1) * 0.975)]]
        if draws
        else None,
    }


def answer_scores(prediction, review):
    declared = review["claims"]
    additional = review["additional_claims"]
    cited = [c["cited_support"] for c in declared if c["cited_support"] != "not_applicable"]
    reference = [c["reference_support"] for c in declared + additional]
    links = review["citation_links"]
    supported_claims = {c["claim_id"] for c in links if c["supports"]}
    relevant = {"direct": 1.0, "partial": 0.5, "tangential": 0.0, "no_answer": 0.0}[
        review["relevance"]
    ]
    # A gap flag with factual claims is a partial output, not a full abstention.
    # Keep this mismatch and the raw review visible rather than editing labels.
    abstained = bool(prediction.get("abstained")) and not (declared or additional)
    result = {
        "reported_abstention": float(prediction.get("abstained", False)),
        "abstention_flag_inconsistent": float(
            bool(prediction.get("abstained")) and bool(declared or additional)
        ),
        "reviewer_responsiveness": relevant,
        "reference_support": m.ratio(reference.count("supported"), len(reference)),
        "cited_support": m.ratio(cited.count("supported"), len(cited)),
        "citation_entailment": m.ratio(sum(c["supports"] for c in links), len(links)),
        "citation_completeness": m.ratio(len(supported_claims), len(declared))
        if prediction.get("evidence")
        else None,
        "relevance": 0.0 if abstained else relevant,
        "direct_answer": float(not abstained and review["relevance"] == "direct"),
        "abstained": float(abstained),
        "declared_claims": len(declared),
        "additional_claims": len(additional),
        "reference_supported_claims": reference.count("supported"),
        "reference_claims": len(reference),
        "cited_supported_claims": cited.count("supported"),
        "cited_claims": len(cited),
        "supported_links": sum(c["supports"] for c in links),
        "links": len(links),
    }
    if prediction["system"] != "base_llm":
        expected = not review["context_sufficient"]
        actual = abstained
        result["context_abstention_correct"] = float(expected == actual)
        result["context_should_abstain"] = expected
    return result


def summarize(rows, metrics):
    return {
        metric: mean_interval(
            row["metrics"][metric] for row in rows if row["metrics"].get(metric) is not None
        )
        for metric in metrics
    }


def paired_comparisons(rows, metrics):
    output = []
    for split in sorted({r["split"] for r in rows}):
        systems = sorted({r["system"] for r in rows if r["split"] == split})
        for a, b in combinations(systems, 2):
            left = {
                r["question_id"]: r["metrics"]
                for r in rows
                if r["split"] == split and r["system"] == a
            }
            right = {
                r["question_id"]: r["metrics"]
                for r in rows
                if r["split"] == split and r["system"] == b
            }
            for metric in metrics:
                values = [
                    left[q][metric] - right[q][metric]
                    for q in sorted(left.keys() & right.keys())
                    if left[q].get(metric) is not None and right[q].get(metric) is not None
                ]
                output.append(
                    {
                        "split": split,
                        "system_a": a,
                        "system_b": b,
                        "metric": metric,
                        **mean_interval(values),
                    }
                )
    return output
