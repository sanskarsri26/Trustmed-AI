import math

import pytest

from trustmed.evaluation import final_metrics as m


def test_numeric_contract():
    for value in (True, math.nan, math.inf, -1, "1"):
        with pytest.raises(ValueError):
            m.finite(value)
    assert m.finite(10, high=10) == 10
    assert m.ratio(0, 0) is None
