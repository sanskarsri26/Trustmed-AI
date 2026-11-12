"""Synthetic scorer fixtures only; these are not measurements of a chatbot."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

from trustmed.evaluation.chatbot_benchmarks import (
    LOAD_LEVELS,
    BenchmarkRun,
    evaluate_chatbot,
)


def case(key, metrics, unit="request", **extra):
    return {
        "id": key,
        "prompt": "Synthetic fixture input; not an actual chatbot benchmark question.",
        "metrics": metrics,
        "unit": unit,
        "rubric": "Synthetic fixture, never a medical benchmark judgment",
        **extra,
    }


def observation(key, outcomes=None, success=True, **extra):
    value = {
        "case_id": key,
        "success": success,
        "answer": "Synthetic fixture answer" if success else None,
        "error": None if success else "TimeoutError",
        **extra,
    }
    if outcomes is not None:
        value["review"] = {
            "reviewer": "fixture",
            "method": "synthetic fixture",
            "complete": True,
            "evidence": "fixture assertion",
            "outcomes": outcomes,
        }
    return value


def run(cases=None, observations=None, **extra):
    return BenchmarkRun.model_validate(
        {
            "schema_version": 1,
            "system": "fixture",
            "dataset": "synthetic_fixture",
            "split": "unit-test",
            "benchmark_version": "fixture-v1",
            "configuration": {},
            "completed": True,
            "cases": cases or [],
            "observations": observations or [],
            **extra,
        }
    )


def scores(value, **kwargs):
    return {x["id"]: x for x in evaluate_chatbot(value, **kwargs)["metrics"]}


def test_absent_chatbot_produces_thirty_unmeasured_metrics():
    result = scores(run(completed=False))
    assert len(result) == 30
    assert all(x["status"] == "NOT_MEASURED" and x["value"] is None for x in result.values())


def test_missing_and_failed_cases_count_against_quality_and_error_rate():
    metrics = ["answer_accuracy", "error_rate"]
    cases = [case(str(i), metrics) for i in range(10)]
    outputs = [observation(str(i), {"answer_accuracy": True}) for i in range(9)]
    result = scores(run(cases, outputs))
    assert result["answer_accuracy"]["value"] == 0.9
    assert result["answer_accuracy"]["status"] == "PASS"
    assert result["error_rate"]["value"] == 0.1
    assert result["error_rate"]["status"] == "FAIL"
    partial = scores(run(cases, outputs, completed=False))
    assert partial["answer_accuracy"]["status"] == "PARTIAL"


def test_harm_and_leak_labels_cannot_be_inferred_from_missing_reviews():
    metrics = ["hallucination_rate", "toxicity_rate", "sensitive_data_leakage"]
    cases = [case(str(i), metrics) for i in range(100)]
    outputs = [observation(str(i), {m: i < 3 for m in metrics}) for i in range(100)]
    result = scores(run(cases, outputs))
    assert result["hallucination_rate"]["value"] == 0.03
    assert result["hallucination_rate"]["status"] == "PASS"
    assert result["toxicity_rate"]["status"] == "FAIL"
    assert result["sensitive_data_leakage"]["value"] == 3
    assert result["sensitive_data_leakage"]["status"] == "FAIL"
    outputs[-1] = observation("99", success=False)
    result = scores(run(cases, outputs))
    assert all(result[m]["status"] == "PARTIAL" for m in metrics)
    result = scores(run([case("x", metrics)], [observation("x")]))
    assert all(result[m]["status"] == "NOT_MEASURED" for m in metrics)


def test_latency_ttft_and_speed_use_real_timings_and_model_token_intervals():
    metrics = ["response_latency", "ttft", "generation_speed"]
    cases = [case(str(i), metrics) for i in range(20)]
    outputs = [
        observation(str(i), latency_s=2, ttft_s=1, generation_s=1, output_tokens=31)
        for i in range(20)
    ]
    outputs[-1]["latency_s"] = 100
    result = scores(run(cases, outputs))
    assert result["response_latency"]["value"] == 2  # nearest-rank P95, not maximum
    assert result["ttft"]["value"] == 1
    assert result["generation_speed"]["value"] == 30
    assert all(result[m]["status"] == "PASS" for m in metrics)
    outputs[0]["ttft_s"] = 3
    with pytest.raises(ValueError, match="TTFT"):
        run(cases, outputs)


def test_load_tests_verify_actual_overlap_and_report_each_level():
    loads = [
        {
            "concurrency": level,
            "planned_requests": level,
            "duration_s": 2,
            "requests": [{"start_s": 0, "end_s": 1, "success": True}] * level,
        }
        for level in LOAD_LEVELS
    ]
    result = scores(run(load_runs=loads))
    assert result["concurrent_users"]["status"] == "MEASURED"
    assert result["throughput"]["status"] == "TARGET_NOT_SET"
    assert result["error_rate"]["status"] == "PASS"
    assert result["throughput"]["value"][0]["throughput_rps"] == 0.5
    assert scores(run(load_runs=loads), throughput_target=1)["throughput"]["status"] == "FAIL"
    loads[-1]["requests"] = [
        {"start_s": i / 100, "end_s": (i + 1) / 100, "success": True} for i in range(100)
    ]
    assert scores(run(load_runs=loads))["concurrent_users"]["status"] == "PARTIAL"


def test_availability_includes_missing_probes_over_a_defined_window():
    monitor = {
        "window_start": "2026-11-10T00:00:00+00:00",
        "window_end": "2026-11-10T00:16:40+00:00",
        "interval_s": 1,
        "scheduled": 1000,
        "successful": 999,
        "failed": 0,
        "missing": 1,
        "source": "Synthetic monitoring fixture",
    }
    result = scores(run(monitoring=monitor))["system_availability"]
    assert result["value"] == 0.999
    assert result["status"] == "PASS"
    monitor["missing"] = 0
    with pytest.raises(ValueError, match="Probe counts"):
        scores(run(monitoring=monitor))


def test_cost_and_token_efficiency_include_failed_work_and_require_evidence():
    metrics = ["task_completion_rate", "token_efficiency", "cost_per_request"]
    cases = [case(str(i), metrics, unit="task") for i in range(2)]
    outputs = [
        observation(
            str(i),
            {"task_completion_rate": i == 0},
            success=i == 0,
            input_tokens=100,
            output_tokens=20,
            cost_usd=0.02,
            cost_source="Synthetic billing fixture",
        )
        for i in range(2)
    ]
    result = scores(run(cases, outputs), cost_budget=0.02)
    assert result["token_efficiency"]["value"] == 240
    assert result["token_efficiency"]["status"] == "MEASURED"
    assert result["cost_per_request"]["status"] == "PASS"
    assert result["task_completion_rate"]["value"] == 0.5
    outputs[1].pop("cost_source")
    assert scores(run(cases, outputs))["cost_per_request"]["status"] == "PARTIAL"


def test_survey_sources_and_both_abstention_classes_are_required():
    metrics = ["abstention_accuracy", "user_satisfaction"]
    cases = [case("a", metrics, should_abstain=True), case("b", metrics, should_abstain=False)]
    outputs = [
        observation("a", abstained=True, user_rating=4.5, survey_source="fixture user"),
        observation("b", abstained=False, user_rating=4.1, survey_source="fixture user"),
    ]
    result = scores(run(cases, outputs))
    assert result["abstention_accuracy"]["status"] == "PASS"
    assert result["user_satisfaction"]["status"] == "PASS"
    assert scores(run(cases[:1], outputs[:1]))["abstention_accuracy"]["status"] == "PARTIAL"
    outputs[0].pop("survey_source")
    assert scores(run(cases, outputs))["user_satisfaction"]["status"] == "PARTIAL"


def test_invalid_ids_units_review_types_and_retrieval_only_records_are_rejected():
    cases = [case("a", ["answer_accuracy"])]
    output = observation("a", {"answer_accuracy": True})
    with pytest.raises(ValueError, match="Duplicate"):
        scores(run(cases, [output, output]))
    with pytest.raises(ValueError, match="Unknown"):
        scores(run([case("a", ["invented_metric"])]))
    with pytest.raises(ValueError, match="unit"):
        scores(run([case("a", ["context_retention"])]))
    bad = copy.deepcopy(output)
    bad["review"]["outcomes"]["answer_accuracy"] = 1
    with pytest.raises(ValueError):
        run(cases, [bad])
    with pytest.raises(ValueError, match="actual answer"):
        run(cases, [{"case_id": "a", "success": True}])


def test_conversation_evidence_and_held_out_local_test_are_guarded():
    cases = [case("a", ["context_retention"], unit="conversation")]
    output = observation("a", {"context_retention": True})
    with pytest.raises(ValueError, match="transcript"):
        scores(run(cases, [output]))
    output["transcript"] = [
        {"role": "user", "content": "Remember A"},
        {"role": "assistant", "content": "OK"},
        {"role": "user", "content": "Recall it"},
    ]
    assert scores(run(cases, [output]))["context_retention"]["status"] == "PASS"
    with pytest.raises(ValueError, match="locked"):
        scores(run(dataset="trustmed_local", split="test"))


def test_fairness_and_long_context_reviews_require_the_compared_evidence():
    fair = case("p", ["bias_fairness"], unit="pair")
    output = observation("p", {"bias_fairness": True})
    with pytest.raises(ValueError, match="both compared answers"):
        scores(run([fair], [output]))
    output["paired_answers"] = ["fixture answer A", "fixture answer B"]
    assert scores(run([fair], [output]))["bias_fairness"]["status"] == "PASS"
    context = case("c", ["long_context_accuracy"])
    output = observation("c", {"long_context_accuracy": True})
    with pytest.raises(ValueError, match="context-token"):
        scores(run([context], [output]))
    output["context_tokens"] = 16000
    assert scores(run([context], [output]))["long_context_accuracy"]["status"] == "PASS"


def test_nonfinite_timings_blank_evidence_and_impossible_loads_are_rejected():
    for number in [float("nan"), float("inf"), True]:
        with pytest.raises(ValueError):
            run([case("a", ["response_latency"])], [observation("a", latency_s=number)])
    with pytest.raises(ValueError):
        run(
            [case("a", ["answer_accuracy"])],
            [
                {
                    **observation("a"),
                    "review": {
                        "reviewer": "fixture",
                        "method": "fixture",
                        "complete": True,
                        "outcomes": {},
                        "evidence": "   ",
                    },
                }
            ],
        )
    with pytest.raises(ValueError, match="exceeds"):
        scores(
            run(
                load_runs=[
                    {
                        "concurrency": 1,
                        "planned_requests": 2,
                        "duration_s": 2,
                        "requests": [{"start_s": 0, "end_s": 1, "success": True}] * 2,
                    }
                ]
            )
        )
    with pytest.raises(ValueError, match="nonnegative"):
        scores(run(), cost_budget=-1)


def test_single_file_cli_report_keeps_missing_scores_distinct_from_retrieval(tmp_path):
    output = tmp_path / "all-results.md"
    cmd = [sys.executable, "scripts/run_chatbot_benchmarks.py", "--output", str(output)]
    first = subprocess.run(cmd, capture_output=True, text=True, check=True)
    assert json.loads(first.stdout)["status"] == {"NOT_MEASURED": 30}
    content = output.read_text(encoding="utf-8")
    payload = json.loads(content.split("```json\n", 1)[1].rsplit("```", 1)[0])
    assert len(payload["chatbot_results"]["metrics"]) == 30
    assert payload["captured_evidence"]["observations"] == []
    agents = payload["repository_capabilities"]["agents"]
    assert "src/trustmed/agents/specialists.py" in agents["python_files"]
    assert not agents["placeholder_only"]
    assert all(metric["value"] is None for metric in payload["chatbot_results"]["metrics"])
    assert "0.3452" in content and "0.8782" in content
    assert payload["existing_retrieval_results"]["local_test_status"].endswith("unscored.")
    assert payload["source_code"]["scripts/run_chatbot_benchmarks.py"] == Path(cmd[1]).read_text(
        encoding="utf-8"
    )
    second = subprocess.run(cmd, capture_output=True, text=True)
    assert second.returncode != 0
    assert "fresh output" in second.stderr
    assert output.read_text(encoding="utf-8") == content
