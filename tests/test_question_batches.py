import json
import time

import pytest

from scripts.benchmark_question_batches import measure_cell, percentile, render


def fake_capture(_base, messages, max_tokens, barrier=None, origin=None):
    if barrier:
        barrier.wait(timeout=5)
    start = time.perf_counter()
    time.sleep(0.005)
    return {
        "success": True,
        "answer": messages[-1]["content"],
        "latency_s": 0.005,
        "ttft_s": 0.001,
        "generation_s": 0.004,
        "output_tokens": 4,
        "start_s": start - origin,
        "end_s": time.perf_counter() - origin,
        "done_reason": "stop",
        "evidence": [{"chunk_id": "fixture-chunk"}],
        "events": [],
    }


@pytest.mark.parametrize("questions,clients,expected", [(1, 5, 5), (5, 1, 5), (10, 5, 10)])
def test_matrix_covers_the_question_pool_and_actual_concurrency(
    tmp_path, monkeypatch, questions, clients, expected
):
    monkeypatch.setattr("scripts.benchmark_question_batches.capture", fake_capture)
    pool = [{"id": str(i), "prompt": f"Synthetic fixture {i}"} for i in range(questions)]
    result = measure_cell("fixture", pool, clients, 192, tmp_path / "traces.jsonl")
    summary = result["summary"]
    assert summary["planned_requests"] == expected
    assert summary["successful_requests"] == expected
    assert summary["distinct_questions_observed"] == questions
    assert summary["observed_peak_in_flight"] == clients
    assert summary["generated_tokens"] == 4 * expected
    assert summary["token_limit_completions"] == 0
    assert all(
        "events" not in row and row["evidence_chunk_ids"] == ["fixture-chunk"]
        for row in result["requests"]
    )
    assert len((tmp_path / "traces.jsonl").read_text().splitlines()) == expected


def test_failed_requests_stay_in_denominators(tmp_path, monkeypatch):
    def fail(_base, _messages, _tokens, barrier=None, origin=None):
        barrier.wait(timeout=5)
        now = time.perf_counter() - origin
        time.sleep(0.01)
        return {
            "success": False,
            "error": "SyntheticTimeout",
            "latency_s": 0.01,
            "start_s": now,
            "end_s": time.perf_counter() - origin,
        }

    monkeypatch.setattr("scripts.benchmark_question_batches.capture", fail)
    result = measure_cell(
        "fixture", [{"id": "a", "prompt": "fixture"}], 1, 192, tmp_path / "traces.jsonl"
    )
    assert result["summary"]["error_rate"] == 1
    assert result["summary"]["throughput_rps"] == 0
    assert result["summary"]["ttft_p95_s"] is None
    assert result["summary"]["successful_latency_p95_s"] is None
    assert "unmeasured" in render({"cells": [result]})


def test_percentile_uses_nearest_rank_and_report_embeds_evidence():
    assert percentile(list(range(1, 21))) == 19
    assert percentile([]) is None
    report = {"cells": [], "fixture": True}
    rendered = render(report)
    payload = json.loads(rendered.split("```json\n")[1].rsplit("```", 1)[0])
    assert payload == report
