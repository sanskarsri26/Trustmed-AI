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
