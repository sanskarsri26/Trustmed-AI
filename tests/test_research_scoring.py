import pytest

from trustmed.evaluation.research_scoring import answer_scores, mean_interval, paired_comparisons


def test_clustered_summary_is_seeded_and_undefined_when_empty():
    assert mean_interval([0, 1, 1]) == mean_interval([0, 1, 1])
    assert mean_interval([])["mean"] is None
    assert mean_interval([1])["ci95"] is None


def test_additional_claims_count_for_common_support_but_no_citations_are_not_false():
    p = {"system": "base_llm", "evidence": [], "abstained": False}
    review = {
        "claims": [
            {"claim_id": "c", "cited_support": "not_applicable", "reference_support": "supported"}
        ],
        "additional_claims": [{"reference_support": "unsupported"}],
        "citation_links": [],
        "relevance": "direct",
    }
    result = answer_scores(p, review)
    assert result["reference_support"] == 0.5
    assert result["cited_support"] is None
    assert result["citation_entailment"] is None
    assert "context_should_abstain" not in result


def test_paired_differences_only_match_queries_with_both_measurements():
    rows = [
        {"system": system, "question_id": q, "split": "test", "metrics": {"score": value}}
        for system, q, value in [("a", "q1", 1), ("b", "q1", 0.5), ("a", "q2", 0)]
    ]
    result = paired_comparisons(rows, ["score"])[0]
    assert result["n"] == 1
    assert result["mean"] == pytest.approx(0.5)


def test_responsive_refusal_is_not_a_direct_factual_answer():
    p = {"system": "trustmed", "abstained": True, "claims": [], "evidence": []}
    review = {
        "claims": [],
        "additional_claims": [],
        "citation_links": [],
        "relevance": "direct",
        "context_sufficient": False,
    }
    result = answer_scores(p, review)
    assert result["reviewer_responsiveness"] == 1
    assert result["direct_answer"] == result["relevance"] == 0
    assert result["context_abstention_correct"] == 1


def test_gap_flag_with_factual_claims_is_retained_as_an_output_mismatch():
    p = {"system": "baseline_rag", "abstained": True, "evidence": [{"evidence_id": "E1"}]}
    review = {
        "claims": [
            {"claim_id": "c", "cited_support": "supported", "reference_support": "supported"}
        ],
        "additional_claims": [],
        "citation_links": [],
        "relevance": "direct",
        "context_sufficient": True,
    }
    result = answer_scores(p, review)
    assert result["reported_abstention"] == result["abstention_flag_inconsistent"] == 1
    assert result["abstained"] == 0
