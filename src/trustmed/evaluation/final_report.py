"""Annotation-aware final report over frozen prediction records."""

from trustmed.evaluation import final_metrics as m


def validate_inputs(questions, predictions, systems):
    ids = [q["id"] for q in questions]
    if not ids or len(set(ids)) != len(ids) or not all(isinstance(i, str) and i for i in ids):
        raise ValueError("nonempty unique question IDs required")
    if not systems or len(set(systems)) != len(systems):
        raise ValueError("nonempty unique system names required")
    keys = set()
    for row in predictions:
        key = row["system"], row["question_id"]
        if key in keys or key[0] not in systems or key[1] not in ids:
            raise ValueError("duplicate or unknown prediction identity")
        keys.add(key)
        claims = [c["id"] for c in row.get("claims", [])]
        if len(set(claims)) != len(claims):
            raise ValueError("duplicate claim ID")
        if "review" in row:
            review = row["review"]
            if not review.get("reviewer") or review.get("method") not in {
                "internal_human",
                "independent_human",
                "model",
            }:
                raise ValueError("reviewer and explicit review method required")
    return keys


def prediction_grid(questions, predictions, systems):
    validate_inputs(questions, predictions, systems)
    by_key = {(row["system"], row["question_id"]): row for row in predictions}
    return [
        {
            **by_key.get((system, q["id"]), {"error": "MissingPrediction"}),
            "system": system,
            "question_id": q["id"],
        }
        for system in systems
        for q in questions
    ]


def observed_metrics(row):
    if row.get("error"):
        return {"failure": True}
    evidence, claims = row.get("evidence", []), row.get("claims", [])
    output = {
        "failure": False,
        "source_balance": m.source_balance(evidence),
        "duplicates": m.duplicate_slots(evidence),
        "overlap": m.passage_overlap(evidence),
        "citation_ids": m.citation_integrity(claims, evidence),
    }
    if "citations" in row:
        output["citation_mapping"] = m.citation_mapping(row["citations"], evidence)
    if "trust_status" in row:
        output["score_contract"] = m.score_contract(
            row.get("trust_score"),
            row["trust_status"],
            abstained=row.get("abstained", False),
            factual_claims=len(claims),
        )
    if "history_message_ids" in row:
        output["memory_safety"] = m.memory_evidence_leaks(evidence, set(row["history_message_ids"]))
    if "experience_evidence" in row:
        output["experience_separation"] = m.experience_separation(
            evidence, row["experience_evidence"], claims, row.get("score_evidence_ids", [])
        )
    if "retrieval_calls" in row:
        output["fresh_retrieval"] = m.fresh_retrieval(
            row["resolved_query"],
            row["retrieval_calls"],
            clarification=row.get("clarification", False),
        )
    return output
