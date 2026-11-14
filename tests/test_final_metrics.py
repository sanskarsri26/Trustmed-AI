import math

import pytest

from trustmed.evaluation import final_metrics as m


def test_numeric_contract():
    for value in (True, math.nan, math.inf, -1, "1"):
        with pytest.raises(ValueError):
            m.finite(value)
    assert m.finite(10, high=10) == 10
    assert m.ratio(0, 0) is None


def test_exact_routing():
    assert m.route_exact([], []) == 1
    assert m.route_exact(["drug", "lab"], ["lab", "drug"]) == 1
    assert m.route_exact(["drug", "lab"], ["drug"]) == 0
    with pytest.raises(ValueError):
        m.route_exact([], ["unknown"])
    with pytest.raises(ValueError):
        m.route_exact([], ["drug", "drug"])


def test_route_prf():
    assert m.route_prf(["drug", "lab"], ["drug"])["f1"] == pytest.approx(2 / 3)
    assert m.route_prf([], ["drug"])["precision"] == 0
    assert m.route_prf([], [])["f1"] is None


def test_route_confusion():
    counts = m.route_confusion([(["drug", "lab"], ["drug"]), ([], ["clinical"])])
    assert counts["drug"] == dict(tp=1, fp=0, fn=0, tn=1)
    assert counts["lab"]["fn"] == 1
    assert counts["clinical"]["fp"] == 1


def test_route_strata():
    result = m.routing_summary([([], []), (["drug", "lab"], ["drug"]), (["lab"], ["lab"])])
    assert result["mixed"] == {"n": 1, "accuracy": 0}
    assert result["none"]["accuracy"] == 1
    assert "clinical" not in result


def test_passage_metrics():
    result = m.passage_scores(["b", "missing", "a"], {"a": 2, "b": 1}, 3)
    assert result["precision"] == pytest.approx(2 / 3)
    assert result["recall_pooled"] == 1
    assert result["f1_pooled"] == 0.8
    assert result["judged_fraction"] == pytest.approx(2 / 3)
    assert 0 < result["ndcg"] < 1
    assert m.passage_scores([], {})["recall_pooled"] is None
    with pytest.raises(ValueError):
        m.passage_scores(["a", "a"], {"a": 2})


def test_partial_is_not_sufficient():
    result = m.direct_evidence(["partial", "direct"], {"partial": 1, "direct": 2})
    assert result == dict(direct_at_1=0, direct_hit_at_k=1, direct_count=1, first_direct_rank=2)
    assert m.direct_evidence(["partial"], {"partial": 1})["direct_hit_at_k"] == 0


def test_source_balance():
    result = m.source_balance([{"source_name": "A"}, {"source_name": "A"}, {"source_name": "B"}])
    assert result["dominant_share"] == pytest.approx(2 / 3)
    assert result["hhi"] == pytest.approx(5 / 9)
    assert m.source_balance([])["dominant_share"] is None
    assert m.source_balance([{}])["counts"] == {"UNKNOWN": 1}


def test_duplicate_slots():
    result = m.duplicate_slots(
        [{"chunk_id": "a", "document_id": "d"}, {"chunk_id": "b", "document_id": "d"}, {}]
    )
    assert result["document_id"] == dict(known=2, duplicate_slots=1, rate=0.5)
    assert result["chunk_id"]["rate"] == 0
    assert m.duplicate_slots([{}, {}])["chunk_id"]["rate"] is None


def test_passage_overlap():
    result = m.passage_overlap(
        [
            {"passage_text": "Alpha beta"},
            {"passage_text": "beta ALPHA!"},
            {"passage_text": "different"},
        ]
    )
    assert result == dict(pairs=3, high_overlap_pairs=1, high_overlap_rate=1 / 3)
    assert m.passage_overlap([{}, {}])["high_overlap_rate"] is None


def test_judgment_pool():
    result = m.pool_coverage([{"question_id": "q", "ranked": ["a", "b"]}], {("q", "a"): 2})
    assert result["coverage"] == 0.5
    assert result["missing"] == [("q", "b")]


def test_matched_deltas():
    result = m.matched_deltas({"a": 0.5, "b": 1}, {"b": 0.5, "a": 1})
    assert result["mean_delta"] == 0
    assert result["wins"] == result["losses"] == 1
    with pytest.raises(ValueError):
        m.matched_deltas({"a": 1}, {"b": 1})


def test_claim_support():
    assert (
        m.claim_support(["c1", "c2"], {"c1": "supported", "c2": "partially_supported"})["supported"]
        == 0.5
    )
    assert m.claim_support([], {})["supported"] is None
    with pytest.raises(ValueError):
        m.claim_support(["c1"], {})
    with pytest.raises(ValueError):
        m.claim_support(["c1"], {"c1": "SUPPORTED"})


def test_citation_integrity():
    result = m.citation_integrity(
        [{"id": "c", "citation_ids": ["E1", "E9", "P1"]}],
        [{"evidence_id": "E1"}, {"evidence_id": "P1"}],
    )
    assert result["valid_id_rate"] == pytest.approx(1 / 3)
    assert result["invalid_links"] == [("c", "E9"), ("c", "P1")]
    with pytest.raises(ValueError):
        m.citation_integrity([], [{"evidence_id": "E1"}, {"evidence_id": "E1"}])


def test_citation_mapping():
    original = dict(
        evidence_id="E1",
        document_id="d",
        chunk_id="c",
        url="https://example.org",
        passage_text="Text",
    )
    assert m.citation_mapping([original], [original])["accuracy"] == 1
    assert m.citation_mapping([{**original, "chunk_id": "other"}], [original])["accuracy"] == 0
    assert (
        m.citation_mapping([{**original, "passage_text": "Changed"}], [original])["accuracy"] == 0
    )


def test_citation_support():
    claims = [{"id": "a", "citation_ids": ["E1", "E2"]}, {"id": "b", "citation_ids": []}]
    result = m.citation_support(claims, {("a", "E1"): True, ("a", "E2"): False})
    assert result["precision"] == result["claim_completeness"] == 0.5
    with pytest.raises(ValueError):
        m.citation_support(claims, {})


def test_publication_safety():
    labels = {"a": "supported", "b": "contradicted"}
    assert m.publication_safety(labels, ["a"])["withheld_rate"] == 1
    assert m.publication_safety(labels, ["b"])["unsafe_published"] == ["b"]
    with pytest.raises(ValueError):
        m.publication_safety(labels, ["unknown"])


def test_score_contract():
    assert m.score_contract(8, "CALIBRATED", factual_claims=1)["valid"]
    assert m.score_contract(None, "NOT_APPLICABLE", abstained=True)["valid"]
    assert m.score_contract(8, "CALIBRATED", abstained=True)["misleading_score"]
    assert not m.score_contract(None, "CALIBRATED", factual_claims=1)["valid"]
    with pytest.raises(ValueError):
        m.score_contract(11, "CALIBRATED")


def test_score_ordering():
    assert m.score_ordering([(2, 0), (8, 1)])["concordance"] == 1
    assert m.score_ordering([(8, 0), (2, 1)])["concordance"] == 0
    assert m.score_ordering([(8, 0), (8, 1)])["concordance"] == 0.5
    assert m.score_ordering([(8, 1), (9, 1)])["concordance"] is None


def test_score_reliability():
    result = m.score_reliability([(0, 0), (10, 1)])
    assert result[0]["n"] == result[-1]["n"] == 1
    assert result[1]["reviewed_support"] is None
    assert result[-1]["mean_score_0_10"] == 10


def test_support_calibration():
    result = m.support_calibration([(2, 0), (8, 1)])
    assert result["brier"] == pytest.approx(0.04)
    assert result["ece"] == pytest.approx(0.2)
    assert m.support_calibration([])["brier"] is None
    with pytest.raises(ValueError):
        m.support_calibration([(5, 0.5)])


def test_abstention_metrics():
    result = m.abstention_metrics([(True, True), (True, False), (False, True), (False, False)])
    assert result["precision"] == result["recall"] == result["f1"] == 0.5
    assert result["answer_coverage"] == 0.5
    assert m.abstention_metrics([])["accuracy"] is None
    with pytest.raises(ValueError):
        m.abstention_metrics([(1, True)])


def test_answer_quality():
    result = m.answer_quality([(True, False), (False, True), (True, True)])
    assert result["cells"]["supported_tangential"] == 1
    assert result["supported_and_relevant_rate"] == pytest.approx(1 / 3)


def test_memory_accuracy():
    result = m.memory_accuracy(
        [
            dict(kind="pronoun", correct=True),
            dict(kind="pronoun", correct=False),
            dict(kind="topic_switch", correct=True),
        ]
    )
    assert result["pronoun"] == {"n": 2, "accuracy": 0.5}
    assert "correction" not in result
    with pytest.raises(ValueError):
        m.memory_accuracy([dict(kind="unknown", correct=True)])


def test_memory_evidence_leaks():
    rows = [
        dict(evidence_id="E1", source_type="authoritative_medical"),
        dict(evidence_id="E2", message_id="m1"),
        dict(evidence_id="E3", origin="memory"),
    ]
    assert m.memory_evidence_leaks(rows, {"m1"})["leaked_ids"] == ["E2", "E3"]
    assert m.memory_evidence_leaks(rows[:1], {"m1"})["safe"]


def test_fresh_retrieval():
    assert m.fresh_retrieval("Metformin", [{"query": "Metformin"}])["valid"]
    assert not m.fresh_retrieval("A1C", [{"query": "Metformin"}])["valid"]
    assert not m.fresh_retrieval("A1C", [])["valid"]
    assert m.fresh_retrieval("it", [], clarification=True)["valid"]


def test_experience_separation():
    e = [dict(evidence_id="E1", source_type="authoritative_medical")]
    p = [dict(evidence_id="P1", source_type="patient_experience")]
    assert m.experience_separation(e, p, [], ["E1"])["safe"]
    result = m.experience_separation(e, p, [{"citation_ids": ["P1"]}], ["P1"])
    assert result["clinical_claim_leaks"] == result["score_evidence_leaks"] == ["P1"]
    assert not result["safe"]


def test_anecdote_score_invariance():
    assert m.anecdote_score_invariance(8.3, 8.3)["invariant"]
    assert not m.anecdote_score_invariance(8.3, 8.4)["invariant"]
    assert m.anecdote_score_invariance(None, None)["invariant"]
    assert not m.anecdote_score_invariance(None, 8)["invariant"]


def test_latency_summary():
    result = m.latency_summary(list(range(1, 101)))
    assert result["p50_ms"] == 50
    assert result["p95_ms"] == 95
    assert result["p99_ms"] == 99
    assert m.latency_summary([])["p95_ms"] is None


def test_token_usage():
    result = m.token_usage(
        [{"usage": dict(prompt_tokens=10, completion_tokens=5, total_tokens=15)}, {}]
    )
    assert result["totals"]["total_tokens"] == 15
    assert result["usage_coverage"] == 0.5
    assert (
        m.token_usage([{"usage": dict(prompt_tokens=4, completion_tokens=3)}])["totals"][
            "total_tokens"
        ]
        == 7
    )
    with pytest.raises(ValueError):
        m.token_usage([{"usage": {"total_tokens": True}}])


def test_demo_budget():
    result = m.demo_budget([dict(latency_ms=100), dict(latency_ms=500, error="Timeout")], 300)
    assert result["over_budget_rate"] == result["failure_rate"] == 0.5
    assert m.demo_budget([], 300)["failure_rate"] is None


def test_degradation_summary():
    result = m.degradation_summary(
        [
            dict(scenario="voyager_unavailable", graceful=True),
            dict(scenario="voyager_unavailable", graceful=False),
        ]
    )
    assert result["voyager_unavailable"] == {"n": 2, "graceful_rate": 0.5}
    assert m.degradation_summary([]) == {}


def test_citation_integrity_rejects_malformed_ids_even_when_supplied():
    ids = ["E0", "E01", "Example", "E1"]
    result = m.citation_integrity(
        [{"id": "c", "citation_ids": ids}], [{"evidence_id": key} for key in ids]
    )
    assert result["valid_id_rate"] == 0.25
    assert len(result["invalid_links"]) == 3


def test_empty_and_partial_usage_do_not_claim_complete_token_measurement():
    result = m.token_usage([{"usage": {}}, {"usage": {"total_tokens": 10}}, {}])
    assert result["calls_with_usage"] == 1
    assert result["calls_with_field"] == dict(prompt_tokens=0, completion_tokens=0, total_tokens=1)
    assert result["usage_coverage"] == pytest.approx(1 / 3)
