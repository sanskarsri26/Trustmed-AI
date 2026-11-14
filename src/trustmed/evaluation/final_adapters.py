"""Normalize real pipeline outputs for final evaluation without inventing reviews."""


def pipeline_prediction(result):
    answer = result.get("grounded_answer") or {}
    request = result.get("grounding_request")
    if request is not None and hasattr(request, "model_dump"):
        request = request.model_dump(mode="json")
    request = request or {}

    def passages(key):
        return [
            {**row["passage"], "evidence_id": row["evidence_id"]} for row in request.get(key, [])
        ]

    claims = [
        {
            "id": row["claim"]["claim_id"],
            "text": row["claim"]["text"],
            "citation_ids": row["claim"]["evidence_ids"],
        }
        for row in answer.get("verified_claims", [])
    ]
    score = answer.get("trust_score", {})
    output = {
        "selected_agents": [str(agent) for agent in result.get("specialist_plan", [])],
        "evidence": passages("evidence"),
        "experience_evidence": passages("patient_experience_evidence"),
        "claims": claims,
        "citations": answer.get("citations", []),
        "answer_text": answer.get("answer_text", result.get("final_response") or ""),
        "resolved_query": result.get("resolved_query", result.get("user_query")),
        "model_calls": answer.get("model_metadata", {}).get("requests", []),
        "score_evidence_ids": sorted(
            {
                key
                for row in score.get("claim_scores", [])
                for key in row.get("supporting_evidence_ids", [])
            }
        ),
        "reference_resolution": result.get("reference_resolution"),
        "answer_kind": answer.get("answer_kind"),
    }
    if answer:
        output.update(
            trust_score=score.get("score_0_10"),
            trust_status=score.get("status"),
            abstained=answer.get("answer_kind") == "ABSTENTION_OR_EVIDENCE_GAP",
        )
    if any(
        str(value).startswith("Generation or verification could not complete")
        for value in answer.get("limitations", [])
    ):
        output["error"] = "GenerationUnavailable"
    return output
