"""Experimental evidence-strength policy applied after existing publication checks."""

import re
from functools import lru_cache
from itertools import combinations
from pathlib import Path
from statistics import mean
from typing import Annotated, Literal

import yaml
from pydantic import Field

from trustmed.latency import timed
from trustmed.schemas.common import Contract

Weight = Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)]


class Suitability(Contract):
    drug_label: Weight
    public_health: Weight
    education: Weight


class Family(Contract):
    reputation: Weight
    suitability: Suitability
    verified_document_types: dict[str, Weight] = Field(default_factory=dict)


class Registry(Contract):
    unknown_reputation: Weight
    patient_cap: float = Field(ge=0, le=10)
    sources: dict[str, Family]
    drug_label_terms: str
    public_health_terms: str


@lru_cache
def registry(path=Path(__file__).with_name("source_reputation.yaml")):
    return Registry.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


class SourceQuality(Contract):
    evidence_id: str
    family: str
    reputation: Weight
    suitability: Weight
    freshness: Weight
    dated: bool


class ClaimQuality(Contract):
    claim_id: str
    claim_type: str
    quality: Weight
    corroborated: bool
    sources: list[SourceQuality]


class EvidenceScore(Contract):
    score_version: Literal["v2"] = "v2"
    overall_score: float | None
    clinical_score: float | None
    patient_score: float | None
    clinical_share: Weight
    patient_share: Weight
    unsupported_share: Weight
    unsupported_count: int
    contradiction_count: int
    relevance: str
    coverage: Weight
    patient_status: str
    claims: list[ClaimQuality]
    scoring_notes: list[str]


def unit(text):
    without_markers = re.sub(r"\[(?:E|P)\d+\]", "", text, flags=re.I)
    return " ".join(re.findall(r"\w+", without_markers.casefold()))


def claim_quality(row, passages, as_of, config):
    kind = "education"
    for category, pattern in (
        ("drug_label", config.drug_label_terms),
        ("public_health", config.public_health_terms),
    ):
        if re.search(rf"\b(?:{pattern})\b", row.claim.text, re.I):
            kind = category
            break
    sources, provenance = [], []
    for key in sorted(set(row.verified_evidence_ids)):
        passage = passages.get(key)
        if not passage or not passage.chunk_id or not passage.url:
            continue
        name = passage.source_name
        family = config.sources.get(name)
        reputation, suitability = config.unknown_reputation, 0.7
        if family:
            doc_type = passage.metadata.get("verified_document_type")
            reputation = family.verified_document_types.get(str(doc_type), family.reputation)
            suitability = getattr(family.suitability, kind)
        age = (as_of - passage.published_at.date()).days if passage.published_at else -1
        dated = age >= 0
        freshness = (1.0 if age <= 3652 else 0.95) if dated else 0.98
        sources.append(
            SourceQuality(
                evidence_id=key,
                family=name,
                reputation=reputation,
                suitability=suitability,
                freshness=freshness,
                dated=dated,
            )
        )
        provenance.append(
            (
                name if family else "",
                passage.document_id,
                unit(passage.passage_text),
                str(passage.metadata.get("source_identifier") or passage.url),
            )
        )
    strengths = [s.reputation * s.suitability * s.freshness for s in sources]
    # A second independent verified passage can restore a bounded 3% discount.
    best = max(strengths, default=0)
    quality = best * 0.97
    corroborated = False
    for i, j in combinations(range(len(sources)), 2):
        a, b = provenance[i], provenance[j]
        if a[0] and b[0] and all(x != y for x, y in zip(a, b)):
            corroborated = True
            quality = max(
                quality,
                0.97 * max(strengths[i], strengths[j]) + 0.03 * min(strengths[i], strengths[j]),
            )
    return ClaimQuality(
        claim_id=row.claim.claim_id,
        claim_type=kind,
        quality=quality,
        corroborated=corroborated,
        sources=sources,
    )


@timed("trustscore.v2")
def score_answer(
    request, current, published, observations, rejected_observations, relevance, gap, patient_status
):
    config = registry()
    passages = {row.evidence_id: row.passage for row in request.evidence}
    patients = {row.evidence_id for row in request.patient_experience_evidence}
    approved = {row.claim.claim_id for row in published}
    rejected, conflicts, qualities = set(), set(), {}
    for row in current:
        key = unit(row.claim.text)
        if not key:
            continue
        if row.contradictory_evidence_ids or row.state == "CONTRADICTED":
            conflicts.add(key)
        if row.claim.claim_id in approved and row.state == "SUPPORTED":
            scored = claim_quality(row, passages, request.as_of, config)
            if scored.sources:
                if key not in qualities or scored.quality > qualities[key].quality:
                    qualities[key] = scored
                continue
        rejected.add(key)
    for key in conflicts:
        qualities.pop(key, None)
    rejected.update(conflicts)
    rejected -= qualities.keys()
    verified_p = {unit(obs.text) for obs in observations if obs.evidence_id in patients} - {""}
    rejected_p = {unit(text) for text in rejected_observations} - verified_p - {""}
    e, p, u = len(qualities), len(verified_p), len(rejected) + len(rejected_p)
    total = max(e + p + u, 1)
    relevance_factor = {
        "ANSWER_RELEVANT": 1,
        "PARTIALLY_RELEVANT": 0.5,
        "ANSWER_NOT_RELEVANT": 0,
        "ABSTENTION": 0,
    }.get(relevance, 0)
    coverage = 0.75 if gap else 1.0
    clinical = (
        (
            100
            * mean(row.quality for row in qualities.values())
            * relevance_factor
            * coverage
            * (1 - len(conflicts) / max(len(conflicts) + e, 1))
        )
        if e and relevance is not None
        else None
    )
    patient = config.patient_cap if p else None
    overall = (e * (clinical or 0) + p * (patient or 0)) / total if e or p else None
    if e and clinical is None:
        overall = None
    notes = []
    if gap:
        notes.append("The clinical answer has a reported evidence gap.")
    if e and not relevance_factor:
        notes.append("Clinical relevance to the question was unconfirmed.")
    if u:
        notes.append("Withheld factual units in the final attempt receive zero credit.")
    if any(not s.dated for q in qualities.values() for s in q.sources):
        notes.append("Publication dates were unavailable for some clinical sources.")
    return EvidenceScore(
        overall_score=round(overall, 2) if overall is not None else None,
        clinical_score=round(clinical, 2) if clinical is not None else None,
        patient_score=patient,
        clinical_share=e / total,
        patient_share=p / total,
        unsupported_share=u / total,
        unsupported_count=u,
        contradiction_count=len(conflicts),
        relevance=relevance or "UNCHECKED",
        coverage=coverage,
        patient_status=patient_status,
        claims=list(qualities.values()),
        scoring_notes=notes,
    )
