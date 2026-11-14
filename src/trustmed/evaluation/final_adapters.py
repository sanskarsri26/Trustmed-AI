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
        "selected_agents": [
            getattr(agent, "value", str(agent)) for agent in result.get("specialist_plan", [])
        ],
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
        "limitations": answer.get("limitations", []),
        "claim_scores": [
            {"claim_id": row["claim_id"], "score_0_10": 10 * row["calibrated_score"]}
            for row in score.get("claim_scores", [])
            if row.get("calibrated_score") is not None
        ],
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


class GenerationBaseline:
    """Single generation call, optional fixed retriever, no specialist or verifier."""

    def __init__(self, generator, retriever=None, top_k=5):
        if type(top_k) is not int or top_k < 1:
            raise ValueError("positive top_k required")
        self.generator, self.retriever, self.top_k = generator, retriever, top_k

    def __call__(self, request):
        import json
        from time import perf_counter

        from trustmed.orchestration.voyager import TARGET
        from trustmed.schemas.grounding import GroundedDraft

        evidence = []
        if self.retriever is not None:
            for hit in self.retriever.search(request["question"], top_k=self.top_k):
                if hit.evidence:
                    evidence.append(
                        {
                            **hit.evidence.model_dump(mode="json"),
                            "evidence_id": f"E{len(evidence) + 1}",
                        }
                    )
        instructions = (
            "Return JSON only, no markdown, with answer, "
            "claims (claim_id, text, evidence_ids), limitations, "
            "and relationship_unestablished (boolean). Use at most three short factual claims. "
            "Give general medical information; "
            "preserve uncertainty. If you cannot answer, use no claims and explain the gap. "
        )
        instructions += (
            "Use only the supplied evidence and cite its E IDs."
            if self.retriever is not None
            else (
                "Answer from your existing knowledge. "
                "Use empty evidence_ids; no sources are supplied."
            )
        )
        config = self.generator.metadata
        payload = {
            "model": config["model"],
            "temperature": config["temperature"],
            "top_p": 1,
            "max_tokens": config["max_tokens"],
            "messages": [
                {"role": "system", "content": instructions},
                {
                    "role": "user",
                    "content": json.dumps({"question": request["question"], "evidence": evidence}),
                },
            ],
        }
        if config.get("reasoning_effort") is not None:
            payload["reasoning_effort"] = config["reasoning_effort"]
        schema = GroundedDraft.model_json_schema()
        schema["required"] = list(schema["properties"])
        for field in schema["properties"].values():
            field.pop("default", None)
        if config.get("supports_response_schema"):
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "GroundedDraft", "strict": True, "schema": schema},
            }
        else:
            payload["messages"][0]["content"] += " Match this schema: " + json.dumps(schema)
        started = perf_counter()
        body, _ = self.generator._request("POST", "chat/completions", payload)
        try:
            if body.get("model") and not TARGET.fullmatch(body["model"]):
                raise ValueError("unexpected response model")
            choice = body["choices"][0]
            if choice["finish_reason"] != "stop":
                raise ValueError("incomplete baseline output")
            draft = GroundedDraft.model_validate_json(choice["message"]["content"])
        except (KeyError, IndexError, TypeError, ValueError, AttributeError):
            return {
                "error": "MalformedBaselineResponse",
                "evidence": evidence,
                "model_calls": [
                    {
                        "operation": "baseline_generation",
                        "usage": body.get("usage") if isinstance(body, dict) else None,
                        "latency_seconds": perf_counter() - started,
                    }
                ],
            }
        cited = {key for c in draft.claims for key in c.evidence_ids}
        return {
            "answer_text": draft.answer,
            "claims": [
                {"id": c.claim_id, "text": c.text, "citation_ids": c.evidence_ids}
                for c in draft.claims
            ],
            "evidence": evidence,
            "citations": [e for e in evidence if e["evidence_id"] in cited],
            "abstained": not draft.claims or draft.relationship_unestablished,
            "model_calls": [
                {
                    "operation": "baseline_generation",
                    "usage": body.get("usage"),
                    "latency_seconds": perf_counter() - started,
                }
            ],
        }
