import math

import pytest

from trustmed.evaluation import final_metrics as m


def test_numeric_contract():
    for value in (True, math.nan, math.inf, -1, "1"):
        with pytest.raises(ValueError):
            m.finite(value)
    assert m.finite(10, high=10) == 10
    assert m.ratio(0, 0) is None


def test_exact_routing():
    assert m.route_exact([], []) == 1
    assert m.route_exact(["drug", "lab"], ["lab", "drug"]) == 1
    assert m.route_exact(["drug", "lab"], ["drug"]) == 0
    with pytest.raises(ValueError):
        m.route_exact([], ["unknown"])
    with pytest.raises(ValueError):
        m.route_exact([], ["drug", "drug"])


def test_route_prf():
    assert m.route_prf(["drug", "lab"], ["drug"])["f1"] == pytest.approx(2 / 3)
    assert m.route_prf([], ["drug"])["precision"] == 0
    assert m.route_prf([], [])["f1"] is None


def test_route_confusion():
    counts = m.route_confusion([(["drug", "lab"], ["drug"]), ([], ["clinical"])])
    assert counts["drug"] == dict(tp=1, fp=0, fn=0, tn=1)
    assert counts["lab"]["fn"] == 1
    assert counts["clinical"]["fp"] == 1


def test_route_strata():
    result = m.routing_summary([([], []), (["drug", "lab"], ["drug"]), (["lab"], ["lab"])])
    assert result["mixed"] == {"n": 1, "accuracy": 0}
    assert result["none"]["accuracy"] == 1
    assert "clinical" not in result
