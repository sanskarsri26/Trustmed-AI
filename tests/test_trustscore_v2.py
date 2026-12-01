"""Deterministic post-verification scoring invariants; no remote model calls."""

import pytest
from pydantic import ValidationError
from test_grounded_pipeline import claim, evidence, request

from trustmed.schemas.grounding import ExperienceEvidence, ExperienceObservation, VerifiedClaim
from trustmed.trustscore.policy import Registry, registry, score_answer


def clinical(text="A factual unit.", ids=("E1",), state="SUPPORTED"):
    return VerifiedClaim(
        claim=claim(text, ids, text),
        state=state,
        verified_evidence_ids=list(ids),
        rationale="fixture",
        verification_model="fixture",
    )


def calculate(rows=(), passages=None, p=0, rejected=(), relevance="ANSWER_RELEVANT", gap=False):
    ctx = request(*(passages if passages is not None else [evidence()]))
    observations = []
    for i in range(p):
        key = f"P{i + 1}"
        passage = evidence().passage.model_copy(update={"source_type": "patient_experience"})
        ctx.patient_experience_evidence.append(
            ExperienceEvidence(evidence_id=key, rank=i + 1, passage=passage)
        )
        observations.append(ExperienceObservation(evidence_id=key, text=f"Fixture observation {i}"))
    return score_answer(
        ctx,
        rows,
        [r for r in rows if r.state == "SUPPORTED"],
        observations,
        rejected,
        relevance,
        gap,
        "SUPPORTED" if p else "SKIPPED",
    )


def test_registry_bounds_and_missing_weights():
    for invalid in (None, -1, 1.01):
        data = registry().model_dump()
        data["sources"]["CDC"]["reputation"] = invalid
        with pytest.raises(ValidationError):
            Registry.model_validate(data)
    del data["sources"]["CDC"]["reputation"]
    with pytest.raises(ValidationError):
        Registry.model_validate(data)


def test_composition_caps_and_empty_evidence():
    row = clinical()
    base, mixed, dominant = [calculate([row], p=n) for n in range(3)]
    assert base.clinical_score == mixed.clinical_score == dominant.clinical_score
    assert base.overall_score > mixed.overall_score > dominant.overall_score > 10
    assert (mixed.clinical_share, mixed.patient_share) == (0.5, 0.5)
    assert calculate(p=2).overall_score == 10
    assert calculate(p=1, rejected=["unsupported"]).overall_score == 5
    assert calculate(rejected=["unsupported"]).overall_score is None
    assert calculate().overall_score is None
    assert calculate([clinical(ids=("P1",))]).overall_score is None
    assert calculate([row, row]).overall_score == base.overall_score
    assert calculate([row, clinical(row.claim.text + " [E1]")]).claims == base.claims
    assert calculate([row], relevance=None).overall_score is None
    assert calculate([row], rejected=["[P1]", "..."]).overall_score == base.overall_score


def test_relevance_coverage_and_conflicts():
    row = clinical()
    base = calculate([row])
    rejected = clinical("Another claim", (), "UNSUPPORTED")
    conflict = clinical("Another claim", (), "CONTRADICTED")
    assert 0 < calculate([row], gap=True).overall_score < base.overall_score
    assert calculate([row], relevance="ANSWER_NOT_RELEVANT").overall_score == 0
    assert calculate([row], relevance="PARTIALLY_RELEVANT").overall_score < base.overall_score
    partial = calculate([row, rejected])
    assert partial.unsupported_share == 0.5
    assert calculate([row, conflict]).overall_score < partial.overall_score < base.overall_score
    assert calculate([conflict]).overall_score is None


def test_source_attribution_independence_dates_and_suitability():
    row = clinical()
    first = evidence()
    base = calculate([row])
    both = clinical(ids=("E1", "E2", "E2"))
    assert calculate([both], [first, evidence("E2", "CDC")]).overall_score == base.overall_score
    second = evidence("E2", "CDC", "Independent phrasing.")
    assert calculate([both], [first, second]).overall_score > base.overall_score
    assert calculate([row], [first, second]).overall_score == base.overall_score
    assert calculate([row], [evidence(source="Unlisted")]).overall_score < base.overall_score
    assert not base.claims[0].sources[0].dated
    med = evidence(source="DailyMed")
    label = clinical("The drug is indicated for this condition.")
    ordinary = calculate([label], [med])
    assert ordinary.claims[0].sources[0].suitability == 1
    assert ordinary.claims[0].sources[0].reputation == 0.9
    med.passage.metadata["verified_document_type"] = "fda_approved_prescribing_information"
    assert calculate([label], [med]).claims[0].sources[0].reputation == 1
