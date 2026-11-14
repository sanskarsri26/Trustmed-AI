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
    result = r.observed_metrics(
        dict(trust_score=8, trust_status="CALIBRATED", abstained=True, claims=[])
    )
    assert result["score_contract"]["misleading_score"]
    assert result["citation_ids"]["valid_id_rate"] is None
    assert r.observed_metrics({"error": "Unavailable"}) == {"failure": True}


def test_reviewed_metrics():
    row = {
        "claims": [{"id": "a", "citation_ids": ["E1"]}],
        "review": {
            "claims": {"a": "supported"},
            "answer_supported": True,
            "answer_relevant": False,
            "citation_links": [dict(claim_id="a", evidence_id="E1", supports=True)],
        },
    }
    result = r.reviewed_metrics({}, row)
    assert result["claim_support"]["supported"] == 1
    assert result["answer_quality"]["supported_and_relevant_rate"] == 0
    assert result["citation_support"]["precision"] == 1
    assert r.reviewed_metrics({}, {"verification_decisions": ["SUPPORTED"]}) == {}


def test_aggregation_coverage():
    result = r.aggregate_metrics(
        [
            {"metrics": {"rate": None, "nested": {"score": 0.5}}},
            {"metrics": {"rate": 1, "nested": {"score": 1}}},
        ],
        "metrics",
    )
    assert result["rate"] == {"n": 1, "mean": 1}
    assert result["nested.score"] == {"n": 2, "mean": 0.75}


def test_failure_summary():
    result = r.failure_summary([{"error": "secret exception body"}, {"error": "Timeout"}, {}])
    assert result["counts"] == {"Timeout": 1, "UnclassifiedError": 1}
    assert result["failure_rate"] == pytest.approx(2 / 3)


def test_comparison_parity():
    configs = {
        "rag": dict(model="qwen", corpus_sha256="hash", temperature=0, max_tokens=640),
        "base": dict(kind="base_llm", model="qwen", temperature=0, max_tokens=640),
    }
    assert all(r.comparison_parity(configs).values())
    configs["base"]["model"] = "other"
    assert not r.comparison_parity(configs)["same_model"]


def test_build_report():
    report = r.build_report(
        [{"id": "q", "expected_agents": ["lab"]}],
        [{"system": "s", "question_id": "q", "selected_agents": ["lab"], "latency_ms": 10}],
        ["s", "base"],
    )
    assert report["systems"]["base"]["failures"]["failure_rate"] == 1
    assert report["systems"]["s"]["coverage"] == dict(expected=1, present=1, successful=1)
    assert report["systems"]["s"]["reviewed_by_method"]["unreviewed"]["routing_exact"]["mean"] == 1
    assert (
        "claim_support.supported" not in report["systems"]["s"]["reviewed_by_method"]["unreviewed"]
    )
    assert len(report["prediction_sha256"]) == 64


def test_reviewed_diagnostics_integrates_calibration_without_refitting():
    questions = [{"id": "q", "should_abstain": False}]
    row = {
        "question_id": "q",
        "system": "s",
        "abstained": False,
        "trust_score": 8,
        "claims": [{"id": "c"}],
        "claim_scores": [{"claim_id": "c", "score_0_10": 8}],
        "review": {
            "method": "independent_human",
            "reviewer": "reviewer-1",
            "claims": {"c": "supported"},
            "memory": {"kind": "pronoun", "correct": True},
        },
    }
    result = r.build_report(questions, [row], ["s"])["systems"]["s"]["reviewed_diagnostics"][
        "independent_human"
    ]
    assert result["support_calibration"]["brier"] == pytest.approx(0.04)
    assert result["support_calibration"]["n"] == 1
    assert result["memory"]["pronoun"]["accuracy"] == 1
    assert result["abstention"]["accuracy"] == 1
