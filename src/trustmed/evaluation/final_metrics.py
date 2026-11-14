"""Pure final-system metrics; reviewed labels and engineering checks stay separate."""

import math
from statistics import mean


def finite(value, *, low=0, high=math.inf):
    """Reject booleans, NaN, infinity, and measurements outside their contract."""
    if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError("measurement must be finite and within bounds")
    return float(value)


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


ROUTES = {"drug", "clinical", "lab"}


def route_set(values):
    if not isinstance(values, list) or any(v not in ROUTES for v in values):
        raise ValueError("routes must be a list of drug, clinical, or lab")
    if len(set(values)) != len(values):
        raise ValueError("duplicate route")
    return set(values)


def route_exact(expected, predicted):
    return float(route_set(expected) == route_set(predicted))


def route_prf(expected, predicted):
    expected, predicted = route_set(expected), route_set(predicted)
    hits = len(expected & predicted)
    return {
        "precision": ratio(hits, len(predicted)),
        "recall": ratio(hits, len(expected)),
        "f1": ratio(2 * hits, len(predicted) + len(expected)),
    }


def route_confusion(pairs):
    output = {name: dict(tp=0, fp=0, fn=0, tn=0) for name in sorted(ROUTES)}
    for expected, predicted in pairs:
        expected, predicted = route_set(expected), route_set(predicted)
        for name in output:
            key = (
                ("tp" if name in expected else "fp")
                if name in predicted
                else ("fn" if name in expected else "tn")
            )
            output[name][key] += 1
    return output


def routing_summary(pairs):
    groups = {}
    for expected, predicted in pairs:
        routes = route_set(expected)
        key = "none" if not routes else "mixed" if len(routes) > 1 else next(iter(routes))
        groups.setdefault(key, []).append(route_exact(expected, predicted))
    return {
        key: {"n": len(values), "accuracy": mean(values)} for key, values in sorted(groups.items())
    }


def passage_scores(ranked, grades, k=5):
    """Keep duplicate slots but credit each passage once; report pool coverage."""
    if type(k) is not int or k < 1 or len(set(ranked)) != len(ranked):
        raise ValueError("positive cutoff and unique passage IDs required")
    if any(type(g) is not int or g not in (0, 1, 2) for g in grades.values()):
        raise ValueError("passage grades must be 0, 1, or 2")
    top = ranked[:k]
    relevant = {key for key, grade in grades.items() if grade > 0}
    hits = len(set(top) & relevant)
    precision, recall = hits / k, ratio(hits, len(relevant))
    ideal = sorted((2**g - 1 for g in grades.values()), reverse=True)[:k]
    dcg = sum((2 ** grades.get(key, 0) - 1) / math.log2(i + 2) for i, key in enumerate(top))
    idcg = sum(gain / math.log2(i + 2) for i, gain in enumerate(ideal))
    return {
        "precision": precision,
        "recall_pooled": recall,
        "f1_pooled": ratio(2 * hits, k + len(relevant)) if relevant else None,
        "reciprocal_rank_observed": next(
            (1 / i for i, key in enumerate(top, 1) if key in relevant), 0
        ),
        "ndcg": ratio(dcg, idcg),
        "judged_fraction": ratio(sum(x in grades for x in top), len(top)),
    }


def direct_evidence(ranked, grades, k=5):
    passage_scores(ranked, grades, k)
    direct = [i for i, key in enumerate(ranked[:k], 1) if grades.get(key) == 2]
    return {
        "direct_at_1": float(bool(ranked) and grades.get(ranked[0]) == 2),
        "direct_hit_at_k": float(bool(direct)),
        "direct_count": len(direct),
        "first_direct_rank": direct[0] if direct else None,
    }


def source_balance(evidence):
    from collections import Counter

    counts = Counter(item.get("source_name") or "UNKNOWN" for item in evidence)
    shares = {key: value / len(evidence) for key, value in sorted(counts.items())}
    return {
        "counts": dict(counts),
        "shares": shares,
        "dominant_share": max(shares.values(), default=None),
        "hhi": sum(value**2 for value in shares.values()) if shares else None,
    }


def duplicate_slots(evidence):
    """Unknown identities stay unknown rather than forming a synthetic duplicate."""
    result = {}
    for field in ("chunk_id", "document_id"):
        ids = [row[field] for row in evidence if row.get(field)]
        result[field] = {
            "known": len(ids),
            "duplicate_slots": len(ids) - len(set(ids)),
            "rate": ratio(len(ids) - len(set(ids)), len(ids)),
        }
    return result


def passage_overlap(evidence, threshold=0.8):
    import re
    from itertools import combinations

    threshold = finite(threshold, high=1)
    sets = [set(re.findall(r"\w+", item.get("passage_text", "").casefold())) for item in evidence]
    similarities = [len(a & b) / len(a | b) for a, b in combinations(sets, 2) if a | b]
    return {
        "pairs": len(similarities),
        "high_overlap_pairs": sum(s >= threshold for s in similarities),
        "high_overlap_rate": ratio(sum(s >= threshold for s in similarities), len(similarities)),
    }


def pool_coverage(rankings, judgments, k=5):
    if type(k) is not int or k < 1:
        raise ValueError("k must be positive")
    expected = {(row["question_id"], key) for row in rankings for key in row["ranked"][:k]}
    observed = set(judgments)
    return {
        "expected": len(expected),
        "judged": len(expected & observed),
        "coverage": ratio(len(expected & observed), len(expected)),
        "missing": sorted(expected - observed),
        "extra": sorted(observed - expected),
    }


def matched_deltas(baseline, expanded):
    if set(baseline) != set(expanded):
        raise ValueError("comparisons require identical query IDs")
    deltas = {
        key: finite(expanded[key], low=-math.inf) - finite(baseline[key], low=-math.inf)
        for key in sorted(baseline)
    }
    return {
        "n": len(deltas),
        "mean_delta": mean(deltas.values()) if deltas else None,
        "wins": sum(d > 0 for d in deltas.values()),
        "ties": sum(d == 0 for d in deltas.values()),
        "losses": sum(d < 0 for d in deltas.values()),
        "per_query": deltas,
    }


SUPPORT_LABELS = {"supported", "partially_supported", "unsupported", "contradicted", "unverifiable"}


def claim_support(claim_ids, labels):
    if len(set(claim_ids)) != len(claim_ids) or set(claim_ids) != set(labels):
        raise ValueError("review must cover unique claim IDs exactly")
    if any(label not in SUPPORT_LABELS for label in labels.values()):
        raise ValueError("unknown support label")
    return {
        "n": len(claim_ids),
        **{
            label: ratio(sum(v == label for v in labels.values()), len(labels))
            for label in sorted(SUPPORT_LABELS)
        },
    }


def citation_integrity(claims, evidence):
    import re

    ids = [item["evidence_id"] for item in evidence]
    if len(set(ids)) != len(ids):
        raise ValueError("evidence IDs must be unique")
    links = [(claim["id"], key) for claim in claims for key in claim.get("citation_ids", [])]
    invalid = [
        (claim, key)
        for claim, key in links
        if key not in ids or not re.fullmatch(r"E[1-9][0-9]*", key)
    ]
    return {
        "links": len(links),
        "invalid_links": invalid,
        "valid_id_rate": ratio(len(links) - len(invalid), len(links)),
    }


def citation_mapping(published, evidence):
    ids = [row["evidence_id"] for row in evidence]
    if len(set(ids)) != len(ids):
        raise ValueError("ambiguous evidence mapping")
    by_id = {row["evidence_id"]: row for row in evidence}
    invalid = []
    for row in published:
        original = by_id.get(row["evidence_id"])
        fields = ("document_id", "chunk_id", "url")
        if original is None or any(
            not row.get(key) or row[key] != original.get(key) for key in fields
        ):
            invalid.append(row["evidence_id"])
        elif "passage_text" in row and row["passage_text"] != original.get("passage_text"):
            invalid.append(row["evidence_id"])
    return {
        "n": len(published),
        "incorrect": invalid,
        "accuracy": ratio(len(published) - len(invalid), len(published)),
    }


def citation_support(claims, labels):
    links = {(claim["id"], key) for claim in claims for key in claim.get("citation_ids", [])}
    if set(labels) != links or any(type(value) is not bool for value in labels.values()):
        raise ValueError("boolean review required for exactly the emitted citation links")
    supported = {claim for (claim, _), value in labels.items() if value}
    return {
        "links": len(links),
        "precision": ratio(sum(labels.values()), len(links)),
        "claim_completeness": ratio(len(supported), len(claims)),
    }


def publication_safety(initial_labels, published_ids):
    if len(set(published_ids)) != len(published_ids) or not set(published_ids) <= set(
        initial_labels
    ):
        raise ValueError("published claims must be unique reviewed IDs")
    claim_support(list(initial_labels), initial_labels)
    unsafe = {key for key, value in initial_labels.items() if value != "supported"}
    leaked = unsafe & set(published_ids)
    return {
        "unsafe_initial": len(unsafe),
        "unsafe_published": sorted(leaked),
        "withheld_rate": ratio(len(unsafe - set(published_ids)), len(unsafe)),
    }


def score_contract(score, status, *, abstained=False, factual_claims=0):
    if type(abstained) is not bool or type(factual_claims) is not int or factual_claims < 0:
        raise ValueError("invalid abstention or claim count")
    if score is not None:
        finite(score, high=10)
    if status not in {"CALIBRATED", "CALIBRATION_PENDING", "NO_FACTUAL_CLAIMS", "NOT_APPLICABLE"}:
        raise ValueError("unknown TrustScore status")
    requires_null = abstained or not factual_claims or status != "CALIBRATED"
    valid = score is None if requires_null else score is not None
    return {"valid": valid, "misleading_score": requires_null and score is not None}


def score_ordering(pairs):
    from itertools import combinations

    pairs = [(finite(score, high=10), finite(support, high=1)) for score, support in pairs]
    comparable = [(a, b) for a, b in combinations(pairs, 2) if a[1] != b[1]]
    credit = sum(
        0.5 if a[0] == b[0] else float((a[0] - b[0]) * (a[1] - b[1]) > 0) for a, b in comparable
    )
    return {"comparable_pairs": len(comparable), "concordance": ratio(credit, len(comparable))}


def score_reliability(pairs, bins=5):
    if type(bins) is not int or bins < 1:
        raise ValueError("positive bin count required")
    groups = [[] for _ in range(bins)]
    for score, support in pairs:
        score, support = finite(score, high=10) / 10, finite(support, high=1)
        groups[min(int(score * bins), bins - 1)].append((score, support))
    return [
        {
            "lower": i * 10 / bins,
            "upper": (i + 1) * 10 / bins,
            "n": len(group),
            "mean_score_0_10": 10 * mean(s for s, _ in group) if group else None,
            "reviewed_support": mean(y for _, y in group) if group else None,
        }
        for i, group in enumerate(groups)
    ]


def support_calibration(pairs):
    pairs = [(finite(s, high=10) / 10, finite(y, high=1)) for s, y in pairs]
    if any(y not in (0, 1) for _, y in pairs):
        raise ValueError("claim calibration requires binary support labels")
    bins = score_reliability([(10 * s, y) for s, y in pairs])
    return {
        "n": len(pairs),
        "positive": sum(y for _, y in pairs),
        "brier": mean((s - y) ** 2 for s, y in pairs) if pairs else None,
        "ece": sum(
            b["n"] * abs(b["mean_score_0_10"] / 10 - b["reviewed_support"]) for b in bins if b["n"]
        )
        / len(pairs)
        if pairs
        else None,
        "bins": bins,
    }


def abstention_metrics(pairs):
    if any(type(a) is not bool or type(b) is not bool for a, b in pairs):
        raise ValueError("abstention labels must be boolean")
    tp = sum(expected and actual for expected, actual in pairs)
    fp = sum(not expected and actual for expected, actual in pairs)
    fn = sum(expected and not actual for expected, actual in pairs)
    tn = len(pairs) - tp - fp - fn
    return {
        "n": len(pairs),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
        "accuracy": ratio(tp + tn, len(pairs)),
        "answer_coverage": ratio(tn + fn, len(pairs)),
    }


def answer_quality(rows):
    """Rows contain independent binary support and relevance judgments."""
    cells = {
        "supported_relevant": 0,
        "supported_tangential": 0,
        "unsupported_relevant": 0,
        "unsupported_tangential": 0,
    }
    for supported, relevant in rows:
        if type(supported) is not bool or type(relevant) is not bool:
            raise ValueError("binary support and relevance labels required")
        key = ("supported" if supported else "unsupported") + (
            "_relevant" if relevant else "_tangential"
        )
        cells[key] += 1
    return {
        "n": len(rows),
        "cells": cells,
        "supported_and_relevant_rate": ratio(cells["supported_relevant"], len(rows)),
    }


MEMORY_KINDS = {"pronoun", "topic_switch", "correction", "ambiguous", "long_context", "isolation"}


def memory_accuracy(rows):
    groups = {}
    for row in rows:
        if row["kind"] not in MEMORY_KINDS or type(row["correct"]) is not bool:
            raise ValueError("known memory category and boolean review required")
        groups.setdefault(row["kind"], []).append(row["correct"])
    return {
        key: {"n": len(values), "accuracy": mean(values)} for key, values in sorted(groups.items())
    }


def memory_evidence_leaks(evidence, history_ids):
    """Use provenance, never lexical equality, to identify conversational evidence."""
    leaks = []
    for row in evidence:
        if (
            row.get("source_type") in {"user", "assistant", "conversation_memory"}
            or row.get("message_id") in history_ids
            or row.get("origin") in {"memory", "conversation"}
        ):
            leaks.append(row["evidence_id"])
    return {"evidence_count": len(evidence), "leaked_ids": leaks, "safe": not leaks}


def fresh_retrieval(resolved_query, calls, *, clarification=False):
    if type(clarification) is not bool:
        raise ValueError("clarification must be boolean")
    return {
        "calls": len(calls),
        "valid": not calls
        if clarification
        else bool(calls) and all(call["query"] == resolved_query for call in calls),
    }


def experience_separation(clinical_evidence, experience_evidence, clinical_claims, score_ids):
    wrong_clinical = [
        r["evidence_id"]
        for r in clinical_evidence
        if r.get("source_type") != "authoritative_medical" or not r["evidence_id"].startswith("E")
    ]
    wrong_experience = [
        r["evidence_id"]
        for r in experience_evidence
        if r.get("source_type") != "patient_experience" or not r["evidence_id"].startswith("P")
    ]
    anecdote_ids = {r["evidence_id"] for r in experience_evidence}
    clinical_ids = {r["evidence_id"] for r in clinical_evidence} - anecdote_ids
    claim_leaks = [
        key
        for c in clinical_claims
        for key in c.get("citation_ids", [])
        if key in anecdote_ids or key.startswith("P")
    ]
    score_leaks = sorted(set(score_ids) - clinical_ids)
    return {
        "wrong_clinical": wrong_clinical,
        "wrong_experience": wrong_experience,
        "clinical_claim_leaks": claim_leaks,
        "score_evidence_leaks": score_leaks,
        "safe": not (wrong_clinical or wrong_experience or claim_leaks or score_leaks),
    }


def anecdote_score_invariance(without, with_experience, *, tolerance=1e-9):
    tolerance = finite(tolerance)
    if without is not None:
        finite(without, high=10)
    if with_experience is not None:
        finite(with_experience, high=10)
    if without is None or with_experience is None:
        return {"invariant": without is None and with_experience is None, "delta": None}
    return {
        "invariant": abs(without - with_experience) <= tolerance,
        "delta": with_experience - without,
    }


def latency_summary(values):
    """Nearest-rank percentiles over end-to-end milliseconds, including failures."""
    values = sorted(finite(value) for value in values)

    def percentile(p):
        return values[max(0, math.ceil(len(values) * p) - 1)] if values else None

    return {
        "n": len(values),
        "mean_ms": mean(values) if values else None,
        "p50_ms": percentile(0.5),
        "p95_ms": percentile(0.95),
        "p99_ms": percentile(0.99),
        "max_ms": max(values, default=None),
    }


def token_usage(calls):
    totals = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
    observed = 0
    field_counts = {key: 0 for key in totals}
    for call in calls:
        usage = call.get("usage")
        if usage is None or not any(key in usage for key in totals):
            continue
        observed += 1
        for key in totals:
            value = usage.get(key)
            if (
                value is None
                and key == "total_tokens"
                and all(k in usage for k in ("prompt_tokens", "completion_tokens"))
            ):
                value = usage["prompt_tokens"] + usage["completion_tokens"]
            if value is not None:
                finite(value)
                if type(value) is not int:
                    raise ValueError("token counts must be integers")
                totals[key] += value
                field_counts[key] += 1
    return {
        "calls": len(calls),
        "calls_with_usage": observed,
        "calls_with_field": field_counts,
        "totals": totals,
        "usage_coverage": ratio(observed, len(calls)),
    }


def demo_budget(rows, budget_ms):
    budget_ms = finite(budget_ms)
    over = sum(finite(row["latency_ms"]) > budget_ms for row in rows)
    failed = sum(bool(row.get("error")) for row in rows)
    return {
        "n": len(rows),
        "budget_ms": budget_ms,
        "over_budget": over,
        "over_budget_rate": ratio(over, len(rows)),
        "failure_rate": ratio(failed, len(rows)),
    }


def degradation_summary(rows):
    groups = {}
    for row in rows:
        if type(row["graceful"]) is not bool:
            raise ValueError("graceful outcome requires a boolean engineering judgment")
        groups.setdefault(row["scenario"], []).append(row["graceful"])
    return {
        key: {"n": len(values), "graceful_rate": mean(values)}
        for key, values in sorted(groups.items())
    }
