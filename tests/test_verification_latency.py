from concurrent.futures import ThreadPoolExecutor
from contextvars import ContextVar
from datetime import UTC, date, datetime
from threading import Barrier, Event, Lock, get_ident
from typing import ClassVar

import pytest
from sqlalchemy.exc import SQLAlchemyError

from trustmed.schemas import EvidenceItem
from trustmed.schemas.grounding import (
    GeneratedClaim,
    GroundedDraft,
    GroundingEvidence,
    GroundingRequest,
    SupportJudgment,
)
from trustmed.verification import grounded
from trustmed.verification.grounded import verify_draft

TEXT = "A1C may reflect average blood sugar."


def evidence(key="E1", text=TEXT, metadata=None):
    return GroundingEvidence(
        evidence_id=key,
        rank=int(key[1:]),
        passage=EvidenceItem(
            evidence_id=key,
            document_id=f"document-{key}",
            chunk_id=f"chunk-{key}",
            source_name="MedlinePlus",
            source_type="authoritative_medical",
            passage_text=text,
            url=f"https://example.org/{key}",
            retrieved_at=datetime(2026, 1, 1, tzinfo=UTC),
            metadata=metadata or {},
        ),
    )


def request(*items):
    return GroundingRequest(
        request_id="q1",
        query="What is A1C?",
        as_of=date(2026, 1, 1),
        entities=[],
        intents=[],
        specialist_statuses={},
        evidence=list(items),
        evidence_profile={},
        limitations=[],
    )


def claim(key="G1", ids=("E1",), text=TEXT):
    return GeneratedClaim(claim_id=key, text=text, evidence_ids=list(ids))


def draft(*claims):
    return GroundedDraft(answer="", claims=list(claims), limitations=[])


def supported(*args):
    return SupportJudgment(state="SUPPORTED", rationale="Direct statement.")


@pytest.mark.parametrize("rule_state", ["SUPPORTED", "UNSUPPORTED"])
def test_parallel_verification_preserves_order_contradictions_and_graph_checks(rule_state):
    graph = {"graph_evidence": {"claim_id": "rule-1", "supporting_text": TEXT}}
    context = request(evidence(), evidence("E2"), evidence("E3", TEXT + " More context.", graph))
    generated = draft(claim(ids=("E1", "E2")), claim("G2", ("E3",)), claim("G3", ("E9",)))

    def judge(text, item):
        state = "CONTRADICTED" if item.evidence_id == "E2" else "SUPPORTED"
        if item.evidence_id == "E3" and item.passage.passage_text == TEXT:
            state = rule_state
        return SupportJudgment(state=state, rationale="Checked exact passage.")

    sequential = verify_draft(context, generated, judge, lambda passage: True, "fake")
    parallel = verify_draft(context, generated, judge, lambda passage: True, "fake", max_workers=2)
    assert parallel == sequential
    assert [row.claim.claim_id for row in parallel] == ["G1", "G2", "G3"]
    assert parallel[0].state == "CONTRADICTED"
    assert parallel[0].contradictory_evidence_ids == ["E2"]
    assert parallel[1].verified_rule_ids == (["rule-1"] if rule_state == "SUPPORTED" else [])


def test_model_calls_are_bounded_and_inherit_context_while_provenance_stays_on_caller():
    caller = get_ident()
    run_id = ContextVar("verification_test_run", default="unset")
    token = run_id.set("q1")
    lock = Lock()
    together = Barrier(2)
    active = peak = calls = 0
    provenance_threads = []

    def provenance(passage):
        provenance_threads.append(get_ident())
        assert calls == 0
        return True

    def judge(text, item):
        nonlocal active, peak, calls
        assert run_id.get() == "q1"
        run_id.set("worker-local")
        with lock:
            active += 1
            calls += 1
            peak = max(peak, active)
        together.wait(timeout=5)
        with lock:
            active -= 1
        return supported()

    try:
        items = [evidence(f"E{index}") for index in range(1, 5)]
        generated = draft(*(claim(f"G{index}", (f"E{index}",)) for index in range(1, 5)))
        rows = verify_draft(request(*items), generated, judge, provenance, "fake", max_workers=2)
        assert all(row.state == "SUPPORTED" for row in rows)
        assert peak == 2 and calls == 4
        assert provenance_threads == [caller] * 4
        assert run_id.get() == "q1"
    finally:
        run_id.reset(token)


def test_shared_caches_reuse_exact_inputs_and_recheck_changed_payloads():
    item = evidence()
    judgments, provenance_results = {}, {}
    model_calls, provenance_calls = [], []

    def judge(text, passage):
        model_calls.append((text, passage.model_dump_json()))
        return supported()

    def provenance(passage):
        provenance_calls.append(passage.model_dump_json())
        return True

    def verify(row, generated):
        return verify_draft(
            request(row),
            draft(generated),
            judge,
            provenance,
            "fake",
            max_workers=2,
            judgment_cache=judgments,
            provenance_cache=provenance_results,
        )

    verify(item, claim())
    verify(item, claim("G2"))
    assert len(model_calls) == len(provenance_calls) == 1
    verify(item, claim(text="A1C can reflect average blood sugar."))
    assert len(model_calls) == 2 and len(provenance_calls) == 1
    revised = item.model_copy(
        update={
            "passage": item.passage.model_copy(update={"passage_text": TEXT + " More context."})
        }
    )
    verify(revised, claim())
    metadata = item.model_copy(
        update={"passage": item.passage.model_copy(update={"metadata": {"revision": 2}})}
    )
    verify(metadata, claim())
    verify(item.model_copy(update={"rank": 2}), claim())
    assert len(model_calls) == 5 and len(provenance_calls) == 3


def test_graph_sentence_reuses_only_identical_full_evidence():
    item = evidence(metadata={"graph_evidence": {"claim_id": "rule-1", "supporting_text": TEXT}})
    calls = []

    def judge(text, passage):
        calls.append(passage.passage.passage_text)
        return supported()

    rows = verify_draft(request(item), draft(claim()), judge, lambda passage: True, "fake")
    assert rows[0].verified_rule_ids == ["rule-1"]
    assert calls == [TEXT]
    longer = item.model_copy(
        update={
            "passage": item.passage.model_copy(update={"passage_text": TEXT + " More context."})
        }
    )
    verify_draft(request(longer), draft(claim()), judge, lambda passage: True, "fake")
    assert calls == [TEXT, TEXT + " More context.", TEXT]


def test_transport_failure_judgment_and_database_errors_are_retried_on_next_pass():
    class Unavailable(SupportJudgment):
        cacheable: ClassVar[bool] = False

    judgments, provenance_results = {}, {}
    model_calls = provenance_calls = 0

    def judge(text, item):
        nonlocal model_calls
        model_calls += 1
        if model_calls == 1:
            return Unavailable(state="INSUFFICIENT", rationale="Verifier unavailable.")
        return supported()

    def provenance(passage):
        nonlocal provenance_calls
        provenance_calls += 1
        if provenance_calls == 1:
            raise SQLAlchemyError("Temporary failure")
        return True

    def verify():
        return verify_draft(
            request(evidence()),
            draft(claim(), claim("G2")),
            judge,
            provenance,
            "fake",
            judgment_cache=judgments,
            provenance_cache=provenance_results,
        )

    assert all(row.state == "INSUFFICIENT" for row in verify())
    assert not provenance_results and model_calls == 0
    assert all(row.state == "INSUFFICIENT" for row in verify())
    assert not judgments and model_calls == 1
    assert all(row.state == "SUPPORTED" for row in verify())
    assert model_calls == 2 and provenance_calls == 2


def test_verifier_exception_propagates_without_caching_failed_results():
    cache = {}

    def unavailable(text, item):
        raise RuntimeError("Unavailable")

    with pytest.raises(RuntimeError, match="Unavailable"):
        verify_draft(
            request(evidence(), evidence("E2")),
            draft(claim(ids=("E1", "E2"))),
            unavailable,
            lambda passage: True,
            "fake",
            max_workers=2,
            judgment_cache=cache,
        )
    assert not cache


def test_verifier_failure_cancels_queued_work(monkeypatch):
    other_started, release = Event(), Event()
    cancelled = []

    class ObservedExecutor(ThreadPoolExecutor):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            self.submitted = []

        def submit(self, *args, **kwargs):
            future = super().submit(*args, **kwargs)
            self.submitted.append(future)
            return future

        def shutdown(self, wait=True, *, cancel_futures=False):
            super().shutdown(wait=False, cancel_futures=cancel_futures)
            cancelled.extend(future.cancelled() for future in self.submitted)
            release.set()
            super().shutdown(wait=wait)

    def judge(text, item):
        if item.evidence_id == "E1":
            assert other_started.wait(timeout=5)
            raise RuntimeError("Unavailable")
        other_started.set()
        assert release.wait(timeout=5)
        return supported()

    monkeypatch.setattr(grounded, "ThreadPoolExecutor", ObservedExecutor)
    items = [evidence(f"E{index}") for index in range(1, 9)]
    with pytest.raises(RuntimeError, match="Unavailable"):
        verify_draft(
            request(*items),
            draft(claim(ids=tuple(item.evidence_id for item in items))),
            judge,
            lambda passage: True,
            "fake",
            max_workers=2,
        )
    assert any(cancelled)


@pytest.mark.parametrize("workers", [1, 2])
def test_guards_run_before_remote_verification(workers):
    calls = []

    def judge(text, item):
        calls.append(text)
        return supported()

    generated = draft(
        claim("G1", text="You should take your medication."),
        claim("G2", text="A1C may reflect 90 days."),
        claim("G3", text="A1C always reflects average blood sugar."),
        claim("G4", ("E999",)),
        claim("G5", ("E2",)),
    )
    rows = verify_draft(
        request(evidence(), evidence("E2")),
        generated,
        judge,
        lambda passage: passage.evidence_id != "E2",
        "fake",
        max_workers=workers,
    )
    assert [row.state for row in rows] == [
        "UNSUPPORTED",
        "UNSUPPORTED",
        "UNSUPPORTED",
        "INSUFFICIENT",
        "INSUFFICIENT",
    ]
    assert not calls


def test_default_caches_do_not_survive_another_verification_run():
    calls = []

    def judge(text, item):
        calls.append(item.evidence_id)
        return supported()

    for _ in range(2):
        verify_draft(request(evidence()), draft(claim()), judge, lambda passage: True, "fake")
    assert calls == ["E1", "E1"]


@pytest.mark.parametrize("workers", [0, 5, 1.5, True])
def test_invalid_worker_limit_fails_before_verification(workers):
    def unexpected(*args):
        pytest.fail("Invalid configuration must fail before making requests")

    with pytest.raises(ValueError, match="integer from 1 through 4"):
        verify_draft(
            request(evidence()), draft(claim()), unexpected, unexpected, "fake", max_workers=workers
        )
