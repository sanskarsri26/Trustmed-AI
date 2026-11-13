"""Voyager transport tests use a mocked OpenAI-compatible HTTP endpoint."""

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier, get_ident
from types import SimpleNamespace

import pytest
import requests

from trustmed.orchestration.finalization import finalize
from trustmed.orchestration.grounding import GenerationError
from trustmed.orchestration.voyager import BASE_URL, VoyagerGroundedGenerator, VoyagerSettings
from trustmed.schemas.grounding import GroundingRequest

MODEL_ID = "qwen3-30b-a3b"
CATALOG = {
    "id": MODEL_ID,
    "model_type": "chat",
    "context_window": 32768,
    "supports_response_schema": True,
    "reasoning": {"mode": "mapped", "levels": ["none", "high"]},
}
SECRET = "fixture-key"


def response(body=None, *, status=200, headers=None):
    return SimpleNamespace(status_code=status, headers=headers or {}, json=lambda: body)


def completion(content, *, model=MODEL_ID):
    return response(
        {
            "model": model,
            "choices": [{"finish_reason": "stop", "message": {"content": content}}],
            "usage": {"prompt_tokens": 20, "completion_tokens": 10, "total_tokens": 30},
        },
        headers={"x-request-id": "fixture-request", "x-obleth-reasoning-effort": "none"},
    )


@pytest.fixture
def mock_gateway(monkeypatch):
    monkeypatch.setenv("TRUSTMED_VOYAGER_API_KEY", SECRET)
    calls, replies = [], []

    def send(session, method, url, **kwargs):
        assert not session.trust_env
        assert kwargs["allow_redirects"] is False
        assert kwargs["headers"] == {"Authorization": f"Bearer {SECRET}"}
        calls.append((method, url, kwargs["json"], kwargs["timeout"]))
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(requests.Session, "request", send)
    return calls, replies


def grounding_request():
    return GroundingRequest(
        request_id="query1",
        query="What does test X measure?",
        as_of=date(2026, 1, 1),
        entities=[],
        intents=[],
        specialist_statuses={},
        evidence=[
            {
                "evidence_id": "E1",
                "rank": 1,
                "passage": {
                    "evidence_id": "passage",
                    "document_id": "document",
                    "chunk_id": "chunk",
                    "source_name": "Fixture",
                    "source_type": "authoritative_medical",
                    "passage_text": "Test X measures Y.",
                    "retrieved_at": "2026-01-01T00:00:00Z",
                    "url": "https://example.test/fixture",
                },
            }
        ],
        evidence_profile={},
        limitations=[],
    )


def draft(evidence_id="E1"):
    return json.dumps(
        {
            "answer": "Test X measures Y.",
            "claims": [
                {"claim_id": "G1", "text": "Test X measures Y.", "evidence_ids": [evidence_id]}
            ],
            "limitations": [],
            "relationship_unestablished": False,
        }
    )


def test_discovery_generation_verification_and_audit(mock_gateway):
    calls, replies = mock_gateway
    replies.extend(
        [
            response({"data": [CATALOG]}),
            completion(draft()),
            completion('{"state":"SUPPORTED","rationale":"Directly stated."}'),
        ]
    )
    generator = VoyagerGroundedGenerator()
    final = finalize(grounding_request(), generator, generator.verify, lambda _: True)
    assert final.answer_text == "Test X measures Y. [E1]"
    assert final.trust_score.status == "CALIBRATION_PENDING"
    assert final.trust_score.score_0_100 is None
    assert final.trust_score.claim_scores[0].calibrated_score is None
    assert calls[0] == ("GET", BASE_URL + "/models", None, 240)
    for method, url, payload, timeout in calls[1:]:
        assert (method, url, timeout) == ("POST", BASE_URL + "/chat/completions", 240)
        assert payload["model"] == MODEL_ID
        assert payload["reasoning_effort"] == "none"
        assert payload["response_format"]["type"] == "json_schema"
    assert "https://example.test" not in str(calls[1][2])
    assert set(json.loads(calls[2][2]["messages"][1]["content"])) == {"claim", "evidence"}
    assert final.model_metadata["provider"] == "ASU_VOYAGER"
    assert final.model_metadata["requests"][0]["request_id"] == "fixture-request"
    assert final.model_metadata["requests"][1]["usage"]["total_tokens"] == 30
    assert SECRET not in final.model_dump_json()


def test_prompt_json_and_high_effort_when_configured(mock_gateway, monkeypatch):
    calls, replies = mock_gateway
    monkeypatch.setenv("TRUSTMED_VOYAGER_MODEL", MODEL_ID)
    monkeypatch.setenv("TRUSTMED_VOYAGER_REASONING_EFFORT", "high")
    replies.extend(
        [response({"data": [CATALOG | {"supports_response_schema": False}]}), completion(draft())]
    )
    generator = VoyagerGroundedGenerator()
    assert generator.generate(grounding_request()).claims[0].evidence_ids == ["E1"]
    payload = calls[-1][2]
    assert payload["reasoning_effort"] == "high"
    assert "response_format" not in payload
    assert "Match this JSON schema" in payload["messages"][0]["content"]


@pytest.mark.parametrize("status", [429, 502, 503, 504])
def test_retry_after_for_transient_statuses(mock_gateway, monkeypatch, status):
    calls, replies = mock_gateway
    sleeps = []
    monkeypatch.setattr("trustmed.orchestration.voyager.sleep", sleeps.append)
    replies.extend(
        [
            response({"data": [CATALOG]}),
            response(status=status, headers={"Retry-After": "3"}),
            completion(draft()),
        ]
    )
    VoyagerGroundedGenerator().generate(grounding_request())
    assert sleeps == [3]
    assert len(calls) == 3


@pytest.mark.parametrize(
    ("reply", "error"),
    [
        (response(status=401), "authentication failed"),
        (requests.Timeout(SECRET), "timed out"),
        (completion("invalid JSON"), "malformed structured output"),
        (completion(draft(), model="some-other-model"), "unexpected model"),
    ],
)
def test_failure_is_explicit_and_never_retries_or_leaks(mock_gateway, reply, error):
    calls, replies = mock_gateway
    replies.extend([response({"data": [CATALOG]}), reply])
    generator = VoyagerGroundedGenerator()
    with pytest.raises(GenerationError, match=error) as exc:
        generator.generate(grounding_request())
    assert SECRET not in str(exc.value)
    assert len(calls) == 2


def test_discovery_does_not_substitute_another_model(mock_gateway):
    calls, replies = mock_gateway
    replies.append(response({"data": [CATALOG | {"id": "qwen38-27b"}]}))
    with pytest.raises(GenerationError, match="Related Qwen IDs: qwen38-27b"):
        VoyagerGroundedGenerator()
    assert len(calls) == 1


def test_unknown_evidence_is_withheld(mock_gateway):
    _, replies = mock_gateway
    replies.extend(
        [response({"data": [CATALOG]}), completion(draft("E999")), completion(draft("E999"))]
    )
    generator = VoyagerGroundedGenerator()
    final = finalize(grounding_request(), generator, generator.verify, lambda _: True)
    assert not final.citations and not final.verified_claims
    assert final.trust_score.unsupported_claim_count == 1


def test_parallel_finalization_preserves_every_request_audit(mock_gateway, monkeypatch):
    _, replies = mock_gateway
    replies.append(response({"data": [CATALOG]}))
    generator = VoyagerGroundedGenerator()
    context = grounding_request()
    second = context.evidence[0].model_copy(update={"evidence_id": "E2", "rank": 2})
    context = context.model_copy(update={"evidence": [*context.evidence, second]})
    output = json.loads(draft())
    output["claims"].append(
        {"claim_id": "G2", "text": "Test X measures Y.", "evidence_ids": ["E2"]}
    )
    caller = get_ident()
    together = Barrier(2)

    def send(method, route, payload):
        assert method == "POST" and route == "chat/completions"
        data = json.loads(payload["messages"][1]["content"])
        if "claim" in data:
            assert get_ident() != caller
            together.wait(timeout=5)
            key = data["evidence"]["evidence_id"]
            content = '{"state":"SUPPORTED","rationale":"Directly stated."}'
        else:
            key, content = "generation", json.dumps(output)
        reply = completion(content, model=MODEL_ID)
        return reply.json(), {"x-request-id": key}

    monkeypatch.setattr(generator, "_request", send)
    final = finalize(context, generator, generator.verify, lambda _: True)
    assert final.verification_metadata["workers"] == 2
    assert final.verification_metadata["model_judgments"] == 2
    assert [row.claim.claim_id for row in final.verified_claims] == ["G1", "G2"]
    audit = final.model_metadata["requests"]
    assert sorted(row["request_id"] for row in audit) == ["E1", "E2", "generation"]
    assert sum(row["usage"]["total_tokens"] for row in audit) == 90
    audit[0]["usage"]["total_tokens"] = -1
    assert generator.metadata["requests"][0]["usage"]["total_tokens"] == 30
    generator.start_run()
    assert generator.metadata["requests"] == []
    assert SECRET not in final.model_dump_json()


def test_shared_generator_keeps_simultaneous_answers_audits_separate(mock_gateway, monkeypatch):
    _, replies = mock_gateway
    replies.append(response({"data": [CATALOG]}))
    generator = VoyagerGroundedGenerator()
    together = Barrier(2)

    def send(method, route, payload):
        data = json.loads(payload["messages"][1]["content"])
        if "claim" in data:
            key = data["evidence"]["passage"].split()[-1]
            content = '{"state":"SUPPORTED","rationale":"Directly stated."}'
        else:
            key, content = data["question"], draft()
        together.wait(timeout=5)
        reply = completion(content)
        return reply.json(), {"x-request-id": key}

    def answer(key):
        context = grounding_request()
        item = context.evidence[0]
        item = item.model_copy(
            update={
                "passage": item.passage.model_copy(
                    update={"passage_text": f"Test X measures Y. {key}"}
                )
            }
        )
        context = context.model_copy(update={"query": key, "evidence": [item]})
        return finalize(context, generator, generator.verify, lambda _: True)

    monkeypatch.setattr(generator, "_request", send)
    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(answer, ("answer-one", "answer-two")))
    for key, result in zip(("answer-one", "answer-two"), results):
        assert [row["request_id"] for row in result.model_metadata["requests"]] == [key, key]


def test_worker_setting_allows_serial_rollback_and_rejects_excess(monkeypatch):
    monkeypatch.setenv("TRUSTMED_VOYAGER_VERIFICATION_WORKERS", "1")
    assert VoyagerSettings.from_env().verification_workers == 1
    monkeypatch.setenv("TRUSTMED_VOYAGER_VERIFICATION_WORKERS", "5")
    with pytest.raises(GenerationError, match="Invalid TrustMedAI Voyager configuration"):
        VoyagerSettings.from_env()


def test_requires_key_and_rejects_foreign_endpoint(mock_gateway, monkeypatch):
    calls, _ = mock_gateway
    monkeypatch.setenv("TRUSTMED_VOYAGER_BASE_URL", "https://example.test/v1")
    with pytest.raises(GenerationError, match="Invalid TrustMedAI Voyager configuration"):
        VoyagerGroundedGenerator()
    monkeypatch.delenv("TRUSTMED_VOYAGER_BASE_URL")
    monkeypatch.delenv("TRUSTMED_VOYAGER_API_KEY")
    with pytest.raises(GenerationError, match="Set TRUSTMED_VOYAGER_API_KEY"):
        VoyagerGroundedGenerator()
    assert not calls
