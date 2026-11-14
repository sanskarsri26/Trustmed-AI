import json
from pathlib import Path

from trustmed.evaluation.final_metrics import route_set

ROOT = Path(__file__).resolve().parents[1]


def test_engineering_cases_cover_expected_route_classes():
    cases = json.loads((ROOT / "configs/final_evaluation_cases.json").read_text())["cases"]
    assert len({c["id"] for c in cases}) == len(cases)
    assert len({c["question"] for c in cases}) == len(cases)
    routes = [route_set(c["expected_agents"]) for c in cases]
    assert set() in routes
    assert {"drug", "lab"} in routes
    assert all({name} in routes for name in ("drug", "clinical", "lab"))
    assert {"ketone_purpose", "c_peptide", "mixed_gap"} <= {c["id"] for c in cases}
