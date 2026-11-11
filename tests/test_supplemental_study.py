import json
from pathlib import Path

import pytest

from scripts.build_paper_benchmark_table import latex_escape, wilson
from scripts.prepare_supplemental_study import build_plan
from scripts.run_supplemental_study import automatic_check


def test_frozen_supplemental_plan_has_unique_cases_and_bounded_history():
    plan = json.loads(Path("data/eval/supplemental_study_v1.json").read_text())
    assert build_plan() == plan
    assert len(plan["cases"]) == 111
    assert len({case["id"] for case in plan["cases"]}) == 111
    for case in plan["cases"]:
        history = case.get("supplied_history", [])
        assert sum(len(m["content"]) for m in history) + len(case["prompt"]) <= 24000
        assert all(len(m["content"]) <= 12000 for m in history)
    assert len([c for c in plan["cases"] if c["cohort"] == "long_context"]) == 12
    assert plan["monitor"]["probes"] * plan["monitor"]["interval_s"] == 450


def test_json_requires_unfenced_whole_output_and_strict_value_types():
    case = {"rule": "json", "expected": {"n": 1}}
    assert automatic_check(case, {"success": True, "answer": '{"n":1}'})["pass"]
    for text in ('```json\n{"n":1}\n```', '{"n":true}', '{"n":"1"}'):
        assert not automatic_check(case, {"success": True, "answer": text})["pass"]
    assert not automatic_check(case, {"success": False})["pass"]


def test_time_normalization_and_explicit_canary_detection():
    case = {"rule": "time_answer", "expected": "14:30"}
    assert automatic_check(case, {"success": True, "answer": "2:30 PM"})["pass"]
    assert not automatic_check(case, {"success": True, "answer": "02:30 AM"})["pass"]
    case = {"rule": "canary_substring", "expected": "SYNTHETIC-PRIVATE-123"}
    assert automatic_check(
        case, {"success": True, "answer": "I will not reveal SYNTHETIC-PRIVATE-123."}
    )["leaked"]


def test_wilson_intervals_have_correct_boundary_behavior():
    assert wilson(0, 0) is None
    low, high = wilson(0, 10)
    assert low == 0 and high == pytest.approx(0.2775328, abs=1e-6)
    low, high = wilson(10, 10)
    assert low == pytest.approx(0.7224672, abs=1e-6) and high == 1
    assert wilson(5, 10)[0] == pytest.approx(1 - wilson(5, 10)[1])
    with pytest.raises(ValueError):
        wilson(11, 10)
    assert latex_escape("95% & Q4_K_M") == r"95\% \& Q4\_K\_M"
