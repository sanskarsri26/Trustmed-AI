import pytest

from trustmed.evaluation.research_review import (
    AnswerReview,
    PassageReview,
    validate_answer_review,
    validate_passage_review,
)


def test_passage_review_requires_the_exact_pool():
    packet = {"reference_evidence": [{"passage_id": "R1"}]}
    review = PassageReview(passages=[], pool_sufficient=False, sufficiency_rationale="No evidence")
    with pytest.raises(ValueError, match="complete blinded pool"):
        validate_passage_review(packet, review)


def test_basellm_cited_support_is_not_misreported_as_factual_incorrectness():
    packet = {"claims": [{"id": "c", "citation_ids": []}], "cited_evidence": []}
    review = AnswerReview(
        additional_claims=[],
        claims=[
            dict(
                claim_id="c",
                cited_support="not_applicable",
                reference_support="supported",
                rationale="Common source supports it",
            )
        ],
        citation_links=[],
        relevance="direct",
        context_sufficient=False,
        context_sufficiency_rationale="No retrieval",
        answer_rationale="Direct",
    )
    validate_answer_review(packet, review)
    review.claims[0].cited_support = "supported"
    with pytest.raises(ValueError, match="not applicable"):
        validate_answer_review(packet, review)


def test_unknown_citations_cannot_receive_support():
    packet = {
        "claims": [{"id": "c", "citation_ids": ["E9"]}],
        "cited_evidence": [{"evidence_id": "E1"}],
    }
    review = AnswerReview(
        additional_claims=[],
        claims=[
            dict(
                claim_id="c",
                cited_support="unsupported",
                reference_support="supported",
                rationale="Wrong citation",
            )
        ],
        citation_links=[dict(claim_id="c", evidence_id="E9", supports=True, rationale="Invalid")],
        relevance="direct",
        context_sufficient=True,
        context_sufficiency_rationale="Enough",
        answer_rationale="Direct",
    )
    with pytest.raises(ValueError, match="unavailable evidence"):
        validate_answer_review(packet, review)


def test_required_key_schema_includes_irrelevant_passages_and_all_links():
    from trustmed.evaluation.review_schema import complete_review_schema, decode_review

    packet = {"reference_evidence": [{"passage_id": "R1"}, {"passage_id": "R2"}]}
    schema = complete_review_schema(packet, "passage", PassageReview.model_json_schema())
    assert schema["properties"]["passages"]["required"] == ["R1", "R2"]
    decoded = decode_review(
        {"passages": {"R1": {"grade": 0, "rationale": "Irrelevant"}}}, packet, "passage"
    )
    assert decoded["passages"][0]["passage_id"] == "R1"
    packet = {
        "claims": [{"id": "c", "citation_ids": ["E1", "E2"]}],
        "cited_evidence": [{"evidence_id": "E1"}],
    }
    schema = complete_review_schema(packet, "answer", AnswerReview.model_json_schema())
    assert schema["properties"]["citation_links"]["required"] == ["L1", "L2"]
    assert (
        "not_applicable"
        not in schema["properties"]["claims"]["properties"]["c"]["properties"]["cited_support"][
            "enum"
        ]
    )
