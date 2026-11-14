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
    }
    if "claims" in row:
        output["citation_ids"] = m.citation_integrity(claims, evidence)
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


def reviewed_metrics(question, row):
    if row.get("error"):
        return {}
    output = {}
    if "expected_agents" in question and "selected_agents" in row:
        output["routing_exact"] = m.route_exact(question["expected_agents"], row["selected_agents"])
        output["routing_prf"] = m.route_prf(question["expected_agents"], row["selected_agents"])
    if "passage_grades" in question and "evidence" in row:
        ranked = [e["chunk_id"] for e in row["evidence"]]
        output["passages"] = m.passage_scores(ranked, question["passage_grades"])
        output["direct_evidence"] = m.direct_evidence(ranked, question["passage_grades"])
    if "should_abstain" in question and "abstained" in row:
        output["abstention"] = m.abstention_metrics(
            [(question["should_abstain"], row["abstained"])]
        )
    review = row.get("review", {})
    if "claims" in review:
        output["claim_support"] = m.claim_support(
            [c["id"] for c in row.get("claims", [])], review["claims"]
        )
    if "citation_links" in review:
        labels = {}
        for link in review["citation_links"]:
            key = link["claim_id"], link["evidence_id"]
            if key in labels:
                raise ValueError("duplicate citation judgment")
            labels[key] = link["supports"]
        output["citation_support"] = m.citation_support(row.get("claims", []), labels)
    if "answer_supported" in review and "answer_relevant" in review:
        output["answer_quality"] = m.answer_quality(
            [(review["answer_supported"], review["answer_relevant"])]
        )
    return output


def numeric_leaves(value, prefix=""):
    for key, item in value.items():
        name = f"{prefix}.{key}" if prefix else key
        if isinstance(item, dict):
            yield from numeric_leaves(item, name)
        elif type(item) in (int, float, bool):
            yield name, float(item)


def aggregate_metrics(rows, key):
    from statistics import mean

    groups = {}
    for row in rows:
        for name, value in numeric_leaves(row[key]):
            groups.setdefault(name, []).append(value)
    return {
        name: {"n": len(values), "mean": mean(values)} for name, values in sorted(groups.items())
    }


def failure_summary(rows):
    from collections import Counter

    counts = Counter()
    for row in rows:
        if row.get("error"):
            code = row.get("error_code") or row["error"]
            # Only class/code-shaped values can enter shareable summaries.
            import re

            safe = (
                code
                if isinstance(code, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}", code)
                else "UnclassifiedError"
            )
            counts[safe] += 1
    return {
        "n": len(rows),
        "failed": sum(counts.values()),
        "counts": dict(sorted(counts.items())),
        "failure_rate": m.ratio(sum(counts.values()), len(rows)),
    }


def comparison_parity(configs):
    """Compare frozen settings; base LLM may omit corpus but must share the model."""
    models = {c.get("model") for c in configs.values()}
    rag = [c for c in configs.values() if c.get("kind") != "base_llm"]
    corpus = {c.get("corpus_sha256") for c in rag}
    generation = {str((c.get("temperature"), c.get("max_tokens"))) for c in configs.values()}
    return {
        "same_model": len(models) == 1 and None not in models,
        "same_rag_corpus": bool(rag) and len(corpus) == 1 and None not in corpus,
        "same_generation_settings": bool(configs)
        and len(generation) == 1
        and all("temperature" in c and "max_tokens" in c for c in configs.values()),
    }


def build_report(questions, predictions, systems, configs=None):
    from trustmed.evaluation.benchmark_agent import fingerprint

    grid = prediction_grid(questions, predictions, systems)
    by_id = {q["id"]: q for q in questions}
    per_question = [
        {
            "system": row["system"],
            "question_id": row["question_id"],
            "review_method": row.get("review", {}).get("method", "unreviewed"),
            "observed": observed_metrics(row),
            "reviewed": reviewed_metrics(by_id[row["question_id"]], row),
        }
        for row in grid
    ]
    summaries = {}
    for system in systems:
        records = [row for row in grid if row["system"] == system]
        scored = [row for row in per_question if row["system"] == system]
        cohorts = sorted({row["review_method"] for row in scored})
        summaries[system] = {
            "coverage": {
                "expected": len(questions),
                "present": sum(row.get("error") != "MissingPrediction" for row in records),
                "successful": sum(not row.get("error") for row in records),
            },
            "failures": failure_summary(records),
            "observed": aggregate_metrics(scored, "observed"),
            "reviewed_diagnostics": {
                method: reviewed_diagnostics(
                    questions,
                    [
                        row
                        for row in records
                        if row.get("review", {}).get("method", "unreviewed") == method
                    ],
                )
                for method in cohorts
            },
            "reviewed_by_method": {
                method: aggregate_metrics(
                    [row for row in scored if row["review_method"] == method], "reviewed"
                )
                for method in cohorts
            },
            "latency": m.latency_summary(
                [row["latency_ms"] for row in records if "latency_ms" in row]
            ),
            "tokens": m.token_usage(
                [call for row in records for call in row.get("model_calls", [])]
            ),
        }
    return {
        "schema_version": "final-evaluation-v1",
        "question_sha256": fingerprint(questions),
        "prediction_sha256": fingerprint(predictions),
        "systems": summaries,
        "comparison_parity": comparison_parity(configs or {}),
        "per_question": per_question,
        "limits": [
            "Unreviewed dimensions remain unscored.",
            "Model reviews are separate from human reviews.",
            "Pooled recall is bounded to judged passages.",
        ],
    }


def reviewed_diagnostics(questions, rows):
    """Caller supplies a single review-method cohort to avoid mixed denominators."""
    by_id = {q["id"]: q for q in questions}
    calibration, ordering, abstentions, routes, memory = [], [], [], [], []
    for row in rows:
        if row.get("error"):
            continue
        q, review = by_id[row["question_id"]], row.get("review", {})
        if "expected_agents" in q and "selected_agents" in row:
            routes.append((q["expected_agents"], row["selected_agents"]))
        if "should_abstain" in q and "abstained" in row:
            abstentions.append((q["should_abstain"], row["abstained"]))
        if "memory" in review:
            memory.append(review["memory"])
        labels = review.get("claims")
        if labels is not None:
            support = m.claim_support([c["id"] for c in row.get("claims", [])], labels)
            scores = row.get("claim_scores", [])
            if len({s["claim_id"] for s in scores}) != len(scores):
                raise ValueError("duplicate calibrated claim score")
            for score in scores:
                if score["claim_id"] in labels:
                    calibration.append(
                        (score["score_0_10"], float(labels[score["claim_id"]] == "supported"))
                    )
            if row.get("trust_score") is not None and support["supported"] is not None:
                ordering.append((row["trust_score"], support["supported"]))
    return {
        "support_calibration": m.support_calibration(calibration),
        "answer_score_ordering": m.score_ordering(ordering),
        "abstention": m.abstention_metrics(abstentions),
        "routing_confusion": m.route_confusion(routes),
        "routing_by_kind": m.routing_summary(routes),
        "memory": m.memory_accuracy(memory),
    }
