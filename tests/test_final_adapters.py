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
