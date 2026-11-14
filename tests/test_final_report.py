import pytest

from trustmed.evaluation import final_report as r


def test_validate_inputs():
    assert r.validate_inputs([{"id": "q"}], [{"system": "s", "question_id": "q"}], ["s"]) == {
        ("s", "q")
    }
    with pytest.raises(ValueError):
        r.validate_inputs([{"id": "q"}], [{"system": "s", "question_id": "q", "review": {}}], ["s"])
    with pytest.raises(ValueError):
        r.validate_inputs([{"id": "q"}], [{"system": "other", "question_id": "q"}], ["s"])


def test_prediction_grid():
    rows = r.prediction_grid(
        [{"id": "a"}, {"id": "b"}], [{"system": "s", "question_id": "a"}], ["s", "other"]
    )
    assert len(rows) == 4
    assert sum(row.get("error") == "MissingPrediction" for row in rows) == 3


def test_observed_metrics():
    result = r.observed_metrics(dict(trust_score=8, trust_status="CALIBRATED", abstained=True))
    assert result["score_contract"]["misleading_score"]
    assert result["citation_ids"]["valid_id_rate"] is None
    assert r.observed_metrics({"error": "Unavailable"}) == {"failure": True}
