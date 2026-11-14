from scripts.run_final_benchmark import capture


def test_capture_strips_judgments_and_redacts_exceptions():
    seen = []

    def adapter(request):
        seen.append(request)
        raise RuntimeError("secret transport body")

    result = capture(adapter, {"id": "q", "question": "Query?", "gold": "private"}, "baseline")
    assert seen == [{"question": "Query?"}]
    assert result["error"] == "RuntimeError"
    assert "secret" not in str(result)
    assert result["latency_ms"] >= 0


def test_capture_keeps_malformed_output_and_retrieval_faults_in_grid():
    from trustmed.evaluation.final_report import build_report

    q = {"id": "q", "question": "Query?"}

    def broken(_):
        raise FileNotFoundError("missing vector artifact")

    predictions = [
        capture(lambda _: "malformed", q, "bad_output"),
        capture(broken, q, "missing_vectors"),
    ]
    report = build_report([q], predictions, ["bad_output", "missing_vectors"])
    assert all(row["failures"]["failure_rate"] == 1 for row in report["systems"].values())
    assert predictions[0]["error"] == "ValueError"
    assert predictions[1]["error"] == "FileNotFoundError"
