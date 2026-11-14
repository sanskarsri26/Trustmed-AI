from trustmed.evaluation.final_adapters import pipeline_prediction


def test_pipeline_normalization_preserves_passage_mapping_and_gap_score():
    result = pipeline_prediction(
        {
            "specialist_plan": ["drug"],
            "grounding_request": {
                "evidence": [
                    {"evidence_id": "E1", "passage": {"chunk_id": "c", "document_id": "d"}}
                ]
            },
            "grounded_answer": {
                "answer_kind": "ABSTENTION_OR_EVIDENCE_GAP",
                "trust_score": {"status": "NOT_APPLICABLE", "score_0_10": None},
            },
        }
    )
    assert result["evidence"] == [{"evidence_id": "E1", "chunk_id": "c", "document_id": "d"}]
    assert result["abstained"] and result["trust_score"] is None
    assert "review" not in result


def test_pipeline_errors_stay_in_failure_denominator():
    assert (
        pipeline_prediction(
            {
                "grounded_answer": {
                    "limitations": ["Generation or verification could not complete: timed out"]
                }
            }
        )["error"]
        == "GenerationUnavailable"
    )


def test_baseline_llm_receives_no_gold_or_retrieved_evidence():
    import json
    from unittest.mock import Mock

    from trustmed.evaluation.final_adapters import GenerationBaseline

    generator = Mock()
    generator.metadata = dict(model="qwen3-30b-a3b", temperature=0, max_tokens=640)
    generator._request.return_value = (
        {
            "choices": [
                {
                    "finish_reason": "stop",
                    "message": {
                        "content": json.dumps(
                            {
                                "answer": "A fact",
                                "claims": [
                                    {"claim_id": "G1", "text": "A fact", "evidence_ids": []}
                                ],
                                "limitations": [],
                            }
                        )
                    },
                }
            ],
            "usage": {"total_tokens": 20},
        },
        {},
    )
    result = GenerationBaseline(generator)({"question": "A query", "gold_answer": "SECRET_GOLD"})
    payload = generator._request.call_args.args[2]
    assert "SECRET_GOLD" not in json.dumps(payload)
    assert result["evidence"] == [] and not result["abstained"]
    assert "trust_score" not in result


def test_pipeline_normalization_uses_route_enum_values():
    from trustmed.schemas.common import AgentType

    result = pipeline_prediction({"specialist_plan": [AgentType.DRUG, AgentType.LAB]})
    assert result["selected_agents"] == ["drug", "lab"]


def test_malformed_baseline_preserves_billed_usage():
    from unittest.mock import Mock

    from trustmed.evaluation.final_adapters import GenerationBaseline

    generator = Mock()
    generator.metadata = dict(model="qwen3-30b-a3b", temperature=0, max_tokens=640)
    generator._request.return_value = (
        {"choices": [{"finish_reason": "length"}], "usage": {"total_tokens": 123}},
        {},
    )
    result = GenerationBaseline(generator)({"question": "Query?"})
    assert result["error"] == "MalformedBaselineResponse"
    assert result["model_calls"][0]["usage"]["total_tokens"] == 123


def test_baseline_requests_the_advertised_structured_schema():
    from unittest.mock import Mock

    from trustmed.evaluation.final_adapters import GenerationBaseline

    generator = Mock()
    generator.metadata = dict(
        model="qwen3-30b-a3b", temperature=0, max_tokens=640, supports_response_schema=True
    )
    generator._request.return_value = ({"choices": []}, {})
    GenerationBaseline(generator)({"question": "Query?"})
    payload = generator._request.call_args.args[2]
    assert payload["response_format"]["json_schema"]["strict"] is True
    schema = payload["response_format"]["json_schema"]["schema"]
    assert set(schema["required"]) == set(schema["properties"])
