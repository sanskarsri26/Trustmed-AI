"""Assemble final pilot research metrics without fitting or tuning the tested system."""

import argparse
import json
from pathlib import Path

from trustmed.evaluation import final_metrics as m
from trustmed.evaluation.benchmark_agent import fingerprint, read_records
from trustmed.evaluation.research_scoring import answer_scores, paired_comparisons, summarize


def build(root):
    folder = root / "review"
    mapping = {r["packet_id"]: r for r in read_records(folder / "private_mapping.jsonl")}
    packets = {
        r["packet_id"]: r
        for name in ("answer", "passage")
        for r in read_records(folder / f"{name}_packets.jsonl")
    }
    reviews = {r["packet_id"]: r for r in read_records(folder / "reviews.jsonl")}
    if set(reviews) != set(packets) or any(r.get("error") for r in reviews.values()):
        raise ValueError("All blinded packets need valid reviews before final research scoring")
    if any(reviews[key]["packet_sha256"] != fingerprint(packet) for key, packet in packets.items()):
        raise ValueError("Reviewed packet changed")
    manifest = json.loads((folder / "manifest.json").read_text())
    if fingerprint(list(mapping.values())) != manifest["mapping_sha256"]:
        raise ValueError("Blinded identity mapping changed")
    if set(mapping) != set(packets):
        raise ValueError("Review mapping must cover exactly the packets")
    predictions = read_records(folder / "predictions.jsonl")
    if fingerprint(predictions) != manifest["prediction_sha256"]:
        raise ValueError("Predictions changed after packet preparation")
    lookup = {(p["system"], p["question_id"]): p for p in predictions}
    if len(lookup) != len(predictions):
        raise ValueError("Duplicate output identities")
    passage_grades, sufficiency = {}, {}
    output_rows, groups, calibration = [], {}, {}
    for pid, meta in mapping.items():
        from trustmed.evaluation.research_review import (
            AnswerReview,
            PassageReview,
            validate_answer_review,
            validate_passage_review,
        )

        if meta["kind"] == "passage":
            validate_passage_review(
                packets[pid], PassageReview.model_validate(reviews[pid]["review"])
            )
        else:
            validate_answer_review(
                packets[pid], AnswerReview.model_validate(reviews[pid]["review"])
            )
        review = reviews[pid]["review"]
        if meta["kind"] == "passage":
            passage_grades[meta["question_id"]] = {
                meta["chunk_ids"][p["passage_id"]]: p["grade"] for p in review["passages"]
            }
            sufficiency[meta["question_id"]] = review["pool_sufficient"]
    for pid, meta in mapping.items():
        if meta["kind"] != "answer":
            continue
        p = lookup[meta["system"], meta["question_id"]]
        if fingerprint(p) != meta["prediction_sha256"]:
            raise ValueError("Prediction changed after blinding")
        review = reviews[pid]["review"]
        if p.get("error"):
            values = {"relevance": 0.0, "direct_answer": 0.0, "failure": 1.0}
        else:
            values = {**answer_scores(p, review), "failure": 0.0}
        values["pool_answerable"] = float(sufficiency[meta["question_id"]])
        values["unnecessary_pool_abstention"] = float(
            bool(values.get("abstained")) and sufficiency[meta["question_id"]]
        )
        if "trust_status" in p:
            values["score_contract_valid"] = float(
                m.score_contract(
                    p.get("trust_score"),
                    p["trust_status"],
                    abstained=p.get("abstained", False),
                    factual_claims=len(p.get("claims", [])),
                )["valid"]
            )
        row = {
            "system": meta["system"],
            "question_id": meta["question_id"],
            "split": meta["split"],
            "metrics": values,
        }
        output_rows.append(row)
        groups.setdefault((meta["split"], meta["system"]), []).append(row)
        labels = {r["claim_id"]: r for r in review["claims"]}
        for score in p.get("claim_scores", []):
            label = labels.get(score["claim_id"])
            if label and label["cited_support"] != "not_applicable":
                calibration.setdefault(meta["split"], []).append(
                    (score["score_0_10"], float(label["cited_support"] == "supported"))
                )
    metrics = [
        "reference_support",
        "cited_support",
        "citation_entailment",
        "citation_completeness",
        "relevance",
        "direct_answer",
        "context_abstention_correct",
        "unnecessary_pool_abstention",
        "additional_claims",
        "score_contract_valid",
        "failure",
        "reported_abstention",
        "abstention_flag_inconsistent",
        "reviewer_responsiveness",
    ]
    answer_groups = []
    for (split, system), rows in sorted(groups.items()):
        ps = [lookup[system, row["question_id"]] for row in rows]
        sums = {
            name: sum(row["metrics"].get(name, 0) for row in rows)
            for name in [
                "reference_supported_claims",
                "reference_claims",
                "cited_supported_claims",
                "cited_claims",
                "supported_links",
                "links",
            ]
        }
        pairs = [
            (
                row["metrics"]["context_should_abstain"],
                bool(row["metrics"].get("abstained")),
            )
            for row in rows
            if "context_should_abstain" in row["metrics"]
        ]
        answer_groups.append(
            {
                "split": split,
                "system": system,
                "queries": len(rows),
                "metrics": summarize(rows, metrics),
                "claim_counts": sums,
                "reference_support_micro": m.ratio(
                    sums["reference_supported_claims"], sums["reference_claims"]
                ),
                "cited_support_micro": m.ratio(
                    sums["cited_supported_claims"], sums["cited_claims"]
                ),
                "citation_entailment_micro": m.ratio(sums["supported_links"], sums["links"]),
                "abstention": m.abstention_metrics(pairs),
                "latency": m.latency_summary([p["latency_ms"] for p in ps]),
                "tokens": m.token_usage([call for p in ps for call in p.get("model_calls", [])]),
            }
        )
    retrieval_rows = []
    questions = {q["id"]: q for q in read_records(folder / "questions.jsonl")}
    for p in read_records(root / "retrieval/predictions.jsonl"):
        ranks = [e["chunk_id"] for e in p.get("evidence", [])[:5]]
        values = {
            **m.passage_scores(ranks, passage_grades[p["question_id"]]),
            **m.direct_evidence(ranks, passage_grades[p["question_id"]]),
        }
        retrieval_rows.append(
            {
                "question_id": p["question_id"],
                "split": questions[p["question_id"]]["split"],
                "system": p["system"],
                "metrics": values,
                "sources": m.source_balance(p["evidence"]),
                "duplicates": m.duplicate_slots(p["evidence"]),
                "overlap": m.passage_overlap(p["evidence"]),
            }
        )
    retrieval_metrics = [
        "precision",
        "recall_pooled",
        "f1_pooled",
        "reciprocal_rank_observed",
        "ndcg",
        "direct_at_1",
        "direct_hit_at_k",
    ]
    retrieval_groups = [
        {
            "split": split,
            "system": system,
            "metrics": summarize(
                [r for r in retrieval_rows if r["split"] == split and r["system"] == system],
                retrieval_metrics,
            ),
        }
        for split in ("validation", "test")
        for system in sorted({r["system"] for r in retrieval_rows})
    ]
    return {
        "scope": (
            "Final model-assisted pilot research evaluation; no independent human/clinical review."
        ),
        "review_coverage": {"expected": len(packets), "successful": len(reviews)},
        "reviewer_models": sorted({r["reviewer"] for r in reviews.values()}),
        "input_sha256": fingerprint([packets, reviews]),
        "answer_groups": answer_groups,
        "answer_per_query": output_rows,
        "answer_paired_deltas": paired_comparisons(output_rows, metrics[:6]),
        "retrieval_groups": retrieval_groups,
        "retrieval_per_query": retrieval_rows,
        "retrieval_paired_deltas": paired_comparisons(retrieval_rows, retrieval_metrics),
        "trustscore_by_split": {
            split: {
                "calibration": m.support_calibration(pairs),
                "ordering": m.score_ordering(pairs),
            }
            for split, pairs in calibration.items()
        },
        "review_tokens": m.token_usage(
            [{"usage": r.get("usage")} for r in read_records(folder / "review_attempts.jsonl")]
        ),
        "limits": [
            (
                "Same base model judges outputs; masking system names "
                "does not remove shared errors or self-preference."
            ),
            "Common-source support is corroboration within the pool, not medical truth.",
            (
                "Cited support for base LLM is not applicable; "
                "reference support is comparable across all systems."
            ),
            "Only 3 queries per validation/test split; topics overlap development.",
            "Bootstrap intervals resample queries, never individual claims or passages.",
            "Calibration diagnostics use frozen scores and model support labels; no refit.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("data/reports/research_final_20261114"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = build(args.root)
    with args.output.open("x") as handle:
        json.dump(report, handle, indent=2, allow_nan=False)
        handle.write("\n")


if __name__ == "__main__":
    main()
