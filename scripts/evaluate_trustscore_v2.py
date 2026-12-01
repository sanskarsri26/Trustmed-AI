"""Replay reviewed development claims. No model calls, free text output, or fitting."""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean, pstdev

from trustmed.schemas.grounding import (
    ExperienceEvidence,
    ExperienceObservation,
    GroundingEvidence,
    GroundingRequest,
    VerifiedClaim,
)
from trustmed.trustscore.policy import claim_quality, registry, score_answer
from trustmed.trustscore.scoring import Calibration, score_claims


def distribution(values):
    return {
        key: round(f(values), 4)
        for key, f in (("mean", mean), ("sd", pstdev), ("min", min), ("max", max))
    }


def diagnostics(pairs, *, probability):
    pos = [s for s, y in pairs if y]
    neg = [s for s, y in pairs if not y]
    out = {
        "count": len(pairs),
        "distribution_0_100": distribution([100 * s for s, y in pairs]),
        "supported_0_100": distribution([100 * s for s in pos]) if pos else None,
        "unsupported_0_100": distribution([100 * s for s in neg]) if neg else None,
        "auc": mean(float(x > y) + 0.5 * (x == y) for x in pos for y in neg)
        if pos and neg
        else None,
    }
    if probability:
        bins = defaultdict(list)
        for s, y in pairs:
            bins[min(9, int(10 * s))].append(s - y)
        out.update(
            brier=mean((s - y) ** 2 for s, y in pairs),
            ece=sum(abs(sum(b)) for b in bins.values()) / len(pairs),
        )
    return out


def sensitivity(source, row, fit):
    """Vary one policy input, keeping the same clinical claim and source."""
    ctx = GroundingRequest(
        request_id="sensitivity",
        query="Fixture question",
        as_of=source.passage.retrieved_at.date(),
        entities=[],
        intents=[],
        specialist_statuses={},
        evidence_profile={},
        limitations=[],
        evidence=[source],
    )
    observations = []
    for key in ("P1", "P2"):
        passage = source.passage.model_copy(
            update={
                "source_type": "patient_experience",
                "source_name": "Synthetic fixture",
                "passage_text": "Fixture " + key,
            }
        )
        ctx.patient_experience_evidence.append(
            ExperienceEvidence(evidence_id=key, passage=passage, rank=len(observations) + 1)
        )
        observations.append(
            ExperienceObservation(evidence_id=key, text="Synthetic observation " + key)
        )
    conflict = row.model_copy(
        update={
            "state": "CONTRADICTED",
            "verified_evidence_ids": [],
            "contradictory_evidence_ids": [source.evidence_id],
            "claim": row.claim.model_copy(
                update={"claim_id": "C2", "text": "Contradicted fixture."}
            ),
        }
    )
    report = {}
    for name, current, published, p, relevance, gap in (
        ("clinical", [row], [row], 0, "ANSWER_RELEVANT", False),
        ("clinical_gap", [row], [row], 0, "ANSWER_RELEVANT", True),
        ("partial_relevance", [row], [row], 0, "PARTIALLY_RELEVANT", False),
        ("irrelevant_withheld", [row], [], 0, "ANSWER_NOT_RELEVANT", False),
        ("contradiction", [row, conflict], [row], 0, "ANSWER_RELEVANT", False),
        ("balanced", [row], [row], 1, "ANSWER_RELEVANT", False),
        ("patient_dominant", [row], [row], 2, "ANSWER_RELEVANT", False),
        ("patient_only", [], [], 1, "ABSTENTION", False),
        ("abstention", [], [], 0, "ABSTENTION", False),
    ):
        v2 = score_answer(
            ctx,
            current,
            published,
            observations[:p],
            [],
            relevance,
            gap,
            "SUPPORTED" if p else "SKIPPED",
        )
        v1 = score_claims(ctx, current, fit).score_0_10 if published else None
        report[name] = {"v1_out_of_10": v1, "v2_out_of_100": v2.overall_score}
    return report


def evaluate(trace, labels, calibration):
    fit = Calibration.load(calibration)
    with labels.open(encoding="utf-8-sig", newline="") as f:
        reviewed = {(r["query_id"], r["claim_id"]): r for r in csv.DictReader(f)}
    old, new, by_family, seen = [], [], defaultdict(list), set()
    controlled = None
    for line in trace.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        if record["split"] not in {"development", "dev"}:
            raise ValueError("This runner accepts the development split only")
        passages = {
            r.evidence_id: r.passage
            for r in map(GroundingEvidence.model_validate, record["evidence_sent"])
        }
        for row in map(
            VerifiedClaim.model_validate,
            record["verified_claims"] + record["removed_or_repaired_claims"],
        ):
            key = record["query_id"], row.claim.claim_id
            label = reviewed.get(key)
            if not label or label["claim_text"] != row.claim.text:
                matches = [
                    k
                    for k, v in reviewed.items()
                    if k[0] == key[0]
                    and k[1].startswith(key[1] + "-revision-")
                    and v["claim_text"] == row.claim.text
                ]
                if len(matches) == 1:
                    key = matches[0]
                    label = reviewed[key]
            if not label or label["claim_text"] != row.claim.text or key in seen:
                continue
            seen.add(key)
            y = int(label["support_label"])
            if y not in (0, 1) or label["split"] != "development":
                raise ValueError("Invalid development label")
            old.append((fit.apply(float(label["raw_z"])), y))
            # Reference date is the latest retrieval timestamp in the frozen inventory.
            date = max(p.retrieved_at.date() for p in passages.values())
            scored = claim_quality(row, passages, date, registry())
            if (
                controlled is None
                and row.state == "SUPPORTED"
                and len(row.verified_evidence_ids) == 1
            ):
                source = next(
                    GroundingEvidence.model_validate(r)
                    for r in record["evidence_sent"]
                    if r["evidence_id"] == row.verified_evidence_ids[0]
                )
                controlled = sensitivity(source, row, fit)
            quality = (
                scored.quality
                if row.state == "SUPPORTED" and not row.contradictory_evidence_ids
                else 0
            )
            new.append((quality, y))
            families = "+".join(sorted({s.family for s in scored.sources})) or "no verified source"
            by_family[families].append(quality * 100)
    if seen != reviewed.keys():
        raise ValueError(f"Unmatched reviewed claims: {len(reviewed.keys() - seen)}")
    return {
        "v1_claim_probability": diagnostics(old, probability=True),
        "v2_claim_quality": diagnostics(new, probability=False),
        "v2_by_source": {k: distribution(v) for k, v in sorted(by_family.items())},
        "reviewed_claim_coverage": len(seen) / len(reviewed),
        "controlled_answer_cases": controlled,
        "relevance_and_completeness": "Not labeled in the development claim packet.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("trace", "labels", "calibration"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.trace, args.labels, args.calibration), indent=2))
