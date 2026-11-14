"""Pure final-system metrics; reviewed labels and engineering checks stay separate."""

import math


def finite(value, *, low=0, high=math.inf):
    """Reject booleans, NaN, infinity, and measurements outside their contract."""
    if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError("measurement must be finite and within bounds")
    return float(value)


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None
