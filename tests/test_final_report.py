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
