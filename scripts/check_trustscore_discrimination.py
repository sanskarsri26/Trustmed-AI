"""Freeze and score a balanced contrastive candidate challenge; never publish its claims."""

import argparse
import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from trustmed.evaluation.benchmark_agent import fingerprint, read_records
from trustmed.evaluation.final_metrics import score_ordering, support_calibration, token_usage
from trustmed.evaluation.provenance import file_sha256
from trustmed.evaluation.research_review import SourceJudge


def prepare(predictions, output):
    cases = []
    for row in read_records(predictions):
        if row["system"] != "trustmed":
            continue
        for claim in row.get("claims", []):
            text = claim["text"]
            match = re.search(r"\b(is|are)\b(?!\s+not\b)", text, re.I)
            if not match or text.lower().startswith("you "):
                continue
            negated = text[: match.end()] + " not" + text[match.end() :]
            for kind, candidate, expected in [("original", text, 1), ("negated", negated, 0)]:
                cases.append(
                    {
                        "id": fingerprint([row["question_id"], claim["id"], kind])[:24],
                        "source_question_id": row["question_id"],
                        "source_prediction_sha256": fingerprint(row),
                        "original_claim_id": claim["id"],
                        "claim_text": candidate,
                        "evidence_ids": claim["citation_ids"],
                        "construction": kind,
                        "constructed_expected_label": expected,
                    }
                )
    if len(cases) < 12:
        raise ValueError("Too few eligible source claims for the challenge")
    payload = {
        "version": "contrastive-candidates-v1",
        "scope": (
            "Synthetic diagnostic using consumed source cases; "
            "not a fresh natural-generation test. No calibration fitting."
        ),
        "predictions_path": str(predictions),
        "predictions_sha256": file_sha256(predictions),
        "cases": sorted(cases, key=lambda row: row["id"]),
    }
    with output.open("x") as handle:
        json.dump(payload, handle, indent=2)
        handle.write("\n")


def score(challenge, calibration_path, output, frozen_labels=None):
    from datetime import date

    from trustmed.db.session import session_factory
    from trustmed.orchestration.voyager import VoyagerGroundedGenerator
    from trustmed.schemas import EvidenceItem
    from trustmed.schemas.grounding import (
        GeneratedClaim,
        GroundedDraft,
        GroundingEvidence,
        GroundingRequest,
    )
    from trustmed.trustscore.scoring import Calibration, score_claims
    from trustmed.verification.grounded import postgres_provenance, verify_draft

    payload = json.loads(challenge.read_text())
    predictions_path = Path(payload["predictions_path"])
    if file_sha256(predictions_path) != payload["predictions_sha256"]:
        raise ValueError("Challenge source predictions changed")
    sources = {fingerprint(row): row for row in read_records(predictions_path)}
    labels = None
    if frozen_labels is not None:
        reviewed = json.loads(frozen_labels.read_text())
        labels = {row["id"]: row for row in reviewed["labels"]}
        if (
            reviewed["challenge_sha256"] != file_sha256(challenge)
            or set(labels) != {row["id"] for row in payload["cases"]}
            or any(
                type(row["support_label"]) is not int or row["support_label"] not in (0, 1)
                for row in labels.values()
            )
        ):
            raise ValueError("Frozen review labels must cover the exact challenge")
    calibration = Calibration.load(calibration_path)
    generator = VoyagerGroundedGenerator()
    judge = SourceJudge(generator)
    sessions = session_factory()
    if output.exists():
        raise ValueError("Use a fresh output directory")
    output.mkdir(parents=True)

    def evaluate(case):
        source = sources[case["source_prediction_sha256"]]
        evidence = [
            GroundingEvidence(
                evidence_id=e["evidence_id"], rank=i, passage=EvidenceItem.model_validate(e)
            )
            for i, e in enumerate(source["evidence"], 1)
        ]
        request = GroundingRequest(
            request_id=case["id"],
            query=source.get("resolved_query") or "Assess the cited claim",
            as_of=date(2026, 11, 14),
            entities=[],
            intents=[],
            specialist_statuses={},
            evidence=evidence,
            evidence_profile={},
            limitations=[],
        )
        draft = GroundedDraft(
            answer=case["claim_text"],
            claims=[
                GeneratedClaim(
                    claim_id="C1", text=case["claim_text"], evidence_ids=case["evidence_ids"]
                )
            ],
            limitations=[],
        )
        generator.start_run()
        with sessions() as session:
            verified = verify_draft(
                request,
                draft,
                generator.verify,
                postgres_provenance(session),
                generator.metadata["model"],
            )
        scored = score_claims(request, verified, calibration)
        verifier_calls = generator.metadata["requests"]
        packet = {
            "packet_id": case["id"],
            "question": "Is the factual claim supported by its cited passage?",
            "answer_text": case["claim_text"],
            "claims": [
                {"id": "C1", "text": case["claim_text"], "citation_ids": case["evidence_ids"]}
            ],
            "cited_evidence": source["evidence"],
            "reference_evidence": [
                {**e, "passage_id": f"R{i}"} for i, e in enumerate(source["evidence"], 1)
            ],
        }
        # Neither construction labels nor verifier decisions/scores enter review.
        if labels is None:
            review = judge.review(packet, "answer")
        else:
            label = labels[case["id"]]
            review = {
                "method": "model",
                "reviewer": label["reviewer"],
                "reused_frozen_label": True,
                "review": {
                    "claims": [
                        {"cited_support": "supported" if label["support_label"] else "unsupported"}
                    ]
                },
            }

        return {
            "id": case["id"],
            "source_question_id": case["source_question_id"],
            "construction": case["construction"],
            "constructed_expected_label": case["constructed_expected_label"],
            "raw_z": scored.claim_scores[0].raw_z,
            "score_0_10": 10 * scored.claim_scores[0].calibrated_score,
            "verification_state": verified[0].state,
            "review": review,
            "verifier_calls": verifier_calls,
        }

    rows = []
    with (
        ThreadPoolExecutor(max_workers=3) as executor,
        (output / "candidate_results.jsonl").open("x") as journal,
    ):
        futures = {executor.submit(evaluate, case): case for case in payload["cases"]}
        for future in as_completed(futures):
            case = futures[future]
            try:
                row = future.result()
            except Exception as exc:
                row = {"id": case["id"], "error": type(exc).__name__}
            rows.append(row)
            journal.write(json.dumps(row, allow_nan=False) + "\n")
            journal.flush()
            print(
                json.dumps(
                    {
                        "id": row["id"],
                        "error": row.get("error") or row.get("review", {}).get("error"),
                    }
                ),
                flush=True,
            )
    if any(row.get("error") or row["review"].get("error") for row in rows):
        raise ValueError("Incomplete candidate/separate-review grid; do not report discrimination")
    pairs = [
        (
            row["score_0_10"],
            int(row["review"]["review"]["claims"][0]["cited_support"] == "supported"),
        )
        for row in rows
    ]
    positive = [score for score, label in pairs if label]
    negative = [score for score, label in pairs if not label]
    if not positive or not negative:
        raise ValueError("Both supported and unsupported scored claims are required")
    import random

    rng = random.Random(573)
    grouped = {}
    for row, pair in zip(rows, pairs):
        grouped.setdefault(row["source_question_id"], []).append(pair)
    boot = sorted(
        score_ordering(
            [pair for key in rng.choices(sorted(grouped), k=len(grouped)) for pair in grouped[key]]
        )["concordance"]
        for _ in range(2000)
    )
    report = {
        "ordering_ci95_by_source_group": [boot[49], boot[1949]],
        "label_source_sha256": file_sha256(frozen_labels) if frozen_labels else None,
        "runtime_inputs": {
            str(path): file_sha256(path)
            for path in [
                Path("src/trustmed/orchestration/grounding.py"),
                Path("src/trustmed/verification/grounded.py"),
                Path("src/trustmed/trustscore/scoring.py"),
            ]
        },
        "scope": payload["scope"],
        "candidates": len(rows),
        "positive": len(positive),
        "negative": len(negative),
        "source_question_groups": len({row["source_question_id"] for row in rows}),
        "score_ordering": score_ordering(pairs),
        "calibration": support_calibration(pairs),
        "score_range_supported": [min(positive), max(positive)] if positive else None,
        "score_range_unsupported": [min(negative), max(negative)] if negative else None,
        "verifier_states": dict(Counter(row["verification_state"] for row in rows)),
        "construction_review_agreement": sum(
            label == row["constructed_expected_label"] for row, (_, label) in zip(rows, pairs)
        )
        / len(rows),
        "challenge_sha256": file_sha256(challenge),
        "calibration_sha256": file_sha256(calibration_path),
        "verifier_usage": token_usage([call for row in rows for call in row["verifier_calls"]]),
        "review_usage": token_usage(
            [] if labels is not None else [{"usage": row["review"].get("usage")} for row in rows]
        ),
        "limits": [
            (
                "AUROC equals pairwise concordance for binary support labels; "
                "ties receive half credit."
            ),
            (
                "Logical negation is a synthetic contrast, "
                "not a representative natural failure distribution."
            ),
            (
                "Verifier and separate-call reviewer share a model family; "
                "no human or independent-model judgment claimed."
            ),
            (
                "Candidates are measured before filtering. "
                "None of these challenge answers is published."
            ),
            "Frozen calibration is evaluated, never fitted on challenge labels.",
        ],
    }
    (output / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "score"))
    parser.add_argument(
        "--predictions",
        type=Path,
        default=Path("data/reports/research_final_20261114/review/predictions.jsonl"),
    )
    parser.add_argument(
        "--challenge",
        type=Path,
        default=Path("configs/trustscore_discrimination_challenge_v1.json"),
    )
    parser.add_argument(
        "--calibration",
        type=Path,
        default=Path("TrustMedAI-Sanskar-Handoff/calibration/trustscore_calibration_v1.json"),
    )
    parser.add_argument("--output", type=Path)
    parser.add_argument("--frozen-labels", type=Path)
    args = parser.parse_args()
    if args.command == "prepare":
        prepare(args.predictions, args.challenge)
    else:
        if args.output is None:
            parser.error("score requires --output")
        score(args.challenge, args.calibration, args.output, args.frozen_labels)


if __name__ == "__main__":
    main()
