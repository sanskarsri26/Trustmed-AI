"""Aggregate verified pipeline audits alongside the existing benchmark reports."""

from collections import Counter
from statistics import median

from trustmed.schemas.grounding import SupportState


def summarize_audits(rows):
    states, experience, memory, tokens = Counter(), Counter(), Counter(), Counter()
    citations, invalid, calibration, durations = Counter(), Counter(), Counter(), []
    for row in rows:
        score = row.get("initial_trust_score", row.get("trust_score", {}))
        initial_ids = {item["claim_id"] for item in score.get("claim_scores", [])}
        outcomes = row.get("removed_or_repaired_claims", []) + row.get("verified_claims", [])
        # Report observed verification decisions, including repair. Claim IDs can recur.
        states.update(outcome["state"] for outcome in outcomes)
        for lane, key in (("E", "citations"), ("P", "patient_experience_citations")):
            for citation in row.get(key, []):
                citations[lane] += 1
                if not citation["evidence_id"].startswith(lane) or not citation.get("url"):
                    invalid[lane] += 1
        for outcome in outcomes:
            supplied = {item["evidence_id"] for item in row.get("evidence_sent", [])}
            invalid["clinical_claim_ids"] += sum(
                key not in supplied for key in outcome["claim"]["evidence_ids"]
            )
        experience.update(
            [row.get("experience_metadata", {}).get("experience_grounding_status", "NOT_RECORDED")]
        )
        memory.update([row.get("resolution", "NOT_RECORDED")])
        calibration.update([row.get("trust_score", {}).get("status", "NOT_RECORDED")])
        calibration["initial_factual_claims"] += len(initial_ids)
        if isinstance(row.get("latency_seconds"), (int, float)):
            durations.append(row["latency_seconds"])
        for call in row.get("model_metadata", {}).get("requests", []):
            for key, value in call.get("usage", {}).items():
                tokens[f"{call['operation']}.{key}"] += value
    total = sum(states.values())
    return {
        "queries": len(rows),
        "verification_decisions": {name: states[name] for name in SupportState.__args__},
        "supported_decision_rate": states["SUPPORTED"] / total if total else None,
        "non_supported_decision_rate": (total - states["SUPPORTED"]) / total if total else None,
        "published_citations": dict(citations),
        "invalid_citation_ids": dict(invalid),
        "calibration_status": dict(calibration),
        "memory_resolution": dict(memory),
        "experience_grounding": dict(experience),
        "median_pipeline_seconds": median(durations) if durations else None,
        "tokens_by_operation": dict(tokens),
        "evidence_gap_responses": sum(
            "retrieved evidence does not establish" in row.get("answer_text", "").lower()
            for row in rows
        ),
    }
