"""Bound repair and render verified claims with canonical citations."""

import re
from threading import Lock
from time import perf_counter
from typing import ClassVar

from pydantic import Field, ValidationError

from trustmed.ingestion.experience import CONTACT
from trustmed.orchestration.grounding import GenerationError
from trustmed.schemas.common import Contract
from trustmed.schemas.grounding import (
    ExperienceDraft,
    ExperienceObservation,
    GroundedDraft,
    SupportJudgment,
    VerifiedClaim,
)
from trustmed.trustscore.scoring import AnswerTrustScore, score_claims
from trustmed.verification.grounded import UNSAFE, verify_draft

INSUFFICIENT = "The retrieved sources do not provide enough evidence to answer that part."
RELATIONSHIP_UNESTABLISHED = "The retrieved evidence does not establish the requested relationship."
EFFECT = re.compile(
    r"^(?:does|do|did|can|could|will|would|might|may) "
    r"(?P<subject>[^?]+?) (?:affect|impact|change|alter|influence|lower|raise|reduce|"
    r"increase|decrease|improve|worsen) (?P<outcome>[^?]+)\??$",
    re.IGNORECASE,
)


def _relationship_terms(request):
    if request.user_asserted_relationship:
        return tuple(
            re.compile(r"\b" + re.escape(term) + r"\b", re.I)
            for term in request.user_asserted_relationship
        )
    match = EFFECT.fullmatch(request.query.strip())
    if not match or any(re.search(r"\b(?:and|or)\b", term, re.I) for term in match.groups()):
        return ()
    patterns = []
    for term in (value.strip() for value in match.groups()):
        aliases = [entity for entity in request.entities if term.casefold() in entity.casefold()]
        alternatives = "|".join(re.escape(name) for name in [term, *aliases])
        patterns.append(re.compile(r"\b(?:" + alternatives + r")\b", re.I))
    return tuple(patterns)


class Citation(Contract):
    evidence_id: str
    chunk_id: str
    document_id: str
    source_name: str
    url: str


class FinalAnswer(Contract):
    answer_text: str
    citations: list[Citation]
    trust_score: AnswerTrustScore
    verified_claims: list[VerifiedClaim]
    removed_or_repaired_claims: list[VerifiedClaim]
    initial_trust_score: AnswerTrustScore
    limitations: list[str]
    model_metadata: dict
    verification_metadata: dict
    pipeline_trace_id: str
    pipeline_version: str
    latency_seconds: float
    patient_experiences: list[ExperienceObservation] = Field(default_factory=list)
    patient_experience_citations: list[Citation] = Field(default_factory=list)
    experience_metadata: dict = Field(default_factory=dict)


EXPERIENCE_DISCLAIMER = (
    "These anecdotes may not represent typical outcomes or establish safety or effectiveness. "
    "They are not medical guidance."
)
GENERALIZATION = re.compile(
    r"\b(?:most|all|many|common(?:ly)?|usually|typical(?:ly)?|prevalence|proves?|"
    r"causes?|guarantees?|recommended|effective|safe|should|must)\b",
    re.I,
)


def _experience_section(request, generator):
    evidence = {row.evidence_id: row for row in request.patient_experience_evidence}
    if not evidence:
        status = {
            "unavailable": "UNAVAILABLE",
            "experience_requested": "NO_MATCHES",
        }.get(request.experience_query_reason, "SKIPPED")
        return [], [], status
    summarize = getattr(generator, "summarize_experiences", None)
    verify = getattr(generator, "verify_experience", None)
    if summarize is None or verify is None:
        return [], [], "UNAVAILABLE"
    observations, citations = [], []
    try:
        draft = ExperienceDraft.model_validate(summarize(request))
        seen = set()
        for item in draft.observations[:2]:
            key = item.evidence_id
            if key not in evidence or key in seen or UNSAFE.search(item.text):
                continue
            if GENERALIZATION.search(item.text) or CONTACT.search(item.text):
                continue
            row = evidence[key]
            if verify(item.text, row).state != "SUPPORTED":
                continue
            passage = row.passage
            if not passage.url or not passage.chunk_id:
                continue
            seen.add(key)
            observations.append(item)
            citations.append(
                Citation(
                    evidence_id=key,
                    chunk_id=passage.chunk_id,
                    document_id=passage.document_id,
                    source_name=passage.source_name,
                    url=passage.url,
                )
            )
    except (GenerationError, ValidationError):
        return [], [], "UNAVAILABLE"
    return observations, citations, "SUPPORTED" if observations else "NO_SUPPORTED_OBSERVATIONS"


class _UnavailableJudgment(SupportJudgment):
    cacheable: ClassVar[bool] = False


def finalize(
    request, generator, verifier, provenance, calibration=None, *, verification_workers=None
):
    started = perf_counter()
    verifier_owner = getattr(verifier, "__self__", None)
    workers = (
        getattr(verifier_owner, "verification_workers", 1)
        if verification_workers is None
        else verification_workers
    )
    if type(workers) is not int or not 1 <= workers <= 4:
        raise ValueError("Verification workers must be an integer from 1 through 4")
    timings = dict.fromkeys(("generation", "verification", "scoring", "patient_experience"), 0.0)
    judgment_cache, provenance_cache = {}, {}
    call_counts = {"model_judgments": 0, "canonical_checks": 0}
    verification_lock = Lock()

    def measured(phase, function, *args, **kwargs):
        before = perf_counter()
        try:
            return function(*args, **kwargs)
        finally:
            timings[phase] += perf_counter() - before

    def score(rows):
        return measured("scoring", score_claims, request, rows, calibration)

    def canonical(passage):
        call_counts["canonical_checks"] += 1
        return provenance(passage)

    limitations = list(request.limitations)
    start_run = getattr(generator, "start_run", None)
    if start_run is not None:
        start_run()
    model = getattr(getattr(verifier, "__self__", None), "metadata", {}).get(
        "model", type(verifier).__name__
    )
    current, attempts = [], 0
    initial = score(current)
    archived = []
    scored = initial
    evidence_gap = False
    relationship_unestablished = False

    def judge(text, evidence):
        with verification_lock:
            call_counts["model_judgments"] += 1
        try:
            return verifier(text, evidence)
        except GenerationError as exc:
            with verification_lock:
                limitations.append(f"Claim verification could not complete ({exc}).")
            return _UnavailableJudgment(state="INSUFFICIENT", rationale="Verifier unavailable.")

    def run(feedback=()):
        draft = GroundedDraft.model_validate(
            measured("generation", generator.generate, request, feedback=feedback)
        )
        if len({claim.claim_id for claim in draft.claims}) != len(draft.claims):
            raise GenerationError("Generated claim IDs are not unique")
        if draft.answer.strip() and not draft.claims and not draft.relationship_unestablished:
            limitations.append("Generation returned no verifiable claims.")
        return (
            measured(
                "verification",
                verify_draft,
                request,
                draft,
                judge,
                canonical,
                model,
                max_workers=workers,
                judgment_cache=judgment_cache,
                provenance_cache=provenance_cache,
            ),
            bool(draft.limitations),
            draft.relationship_unestablished,
        )

    if request.evidence:
        try:
            current, evidence_gap, relationship_unestablished = run()
            initial = scored = score(current)
            failures = [row for row in current if row.state != "SUPPORTED"]
            if failures and not relationship_unestablished:
                attempts = 1
                feedback = tuple(
                    {"claim": row.claim.text, "state": row.state, "reason": row.rationale}
                    for row in failures
                )
                repaired, repaired_gap, repaired_relationship_gap = run(feedback)
                if repaired or repaired_relationship_gap:
                    archived = [row for row in current if row not in repaired]
                    current = repaired
                    evidence_gap = repaired_gap
                    relationship_unestablished = repaired_relationship_gap
                    scored = score(current)
        except (GenerationError, ValidationError, ValueError) as exc:
            message = str(exc) if isinstance(exc, GenerationError) else type(exc).__name__
            limitations.append(f"Generation or verification could not complete ({message}).")

    passages = {row.evidence_id: row.passage for row in request.evidence}
    relationship_terms = _relationship_terms(request)
    on_topic = {
        row.claim.claim_id
        for row in current
        if all(term.search(row.claim.text) for term in relationship_terms)
        and (
            not request.user_asserted_relationship
            or re.search(r"\b(?:causes?|caused|causing|causal)\b", row.claim.text, re.I)
        )
    }
    if relationship_terms and not any(
        row.state == "SUPPORTED" and row.claim.claim_id in on_topic for row in current
    ):
        relationship_unestablished = True
    citations, lines, published = {}, [], []
    for row in current:
        if (
            relationship_unestablished
            or row.claim.claim_id not in on_topic
            or row.state != "SUPPORTED"
            or UNSAFE.search(row.claim.text)
        ):
            archived.append(row)
            continue
        for key in row.verified_evidence_ids:
            passage = passages[key]
            citations[key] = Citation(
                evidence_id=key,
                chunk_id=passage.chunk_id,
                document_id=passage.document_id,
                source_name=passage.source_name,
                url=passage.url,
            )
        markers = " ".join(f"[{key}]" for key in row.verified_evidence_ids)
        lines.append(f"{row.claim.text} {markers}")
        published.append(row)
    if relationship_unestablished:
        lines.append(RELATIONSHIP_UNESTABLISHED)
    elif (
        not lines
        or len(published) != len(on_topic)
        or evidence_gap
        or (initial.unsupported_claim_count and len(current) < initial.factual_claim_count)
    ):
        lines.append(INSUFFICIENT)
    observations, experience_citations, experience_status = measured(
        "patient_experience", _experience_section, request, generator
    )
    if experience_status == "UNAVAILABLE":
        limitations.append("Patient-experience context was unavailable.")
    if observations:
        lines.extend(
            [
                "Patient experiences (anecdotal)",
                *(
                    f"One retrieved discussion described: {item.text} [{item.evidence_id}]"
                    for item in observations
                ),
                EXPERIENCE_DISCLAIMER,
            ]
        )
    return FinalAnswer(
        answer_text="\n\n".join(lines),
        citations=list(citations.values()),
        trust_score=scored,
        verified_claims=published,
        removed_or_repaired_claims=archived,
        initial_trust_score=initial,
        limitations=list(dict.fromkeys(limitations)),
        model_metadata=getattr(generator, "metadata", {}),
        verification_metadata={
            "model": model,
            "version": "cited-passage-v1",
            "repair_attempts": attempts,
            "workers": workers,
            "phase_seconds": timings,
            **call_counts,
            "cached_judgments": len(judgment_cache),
            "cached_passages": len(provenance_cache),
        },
        pipeline_trace_id=request.request_id,
        pipeline_version=request.pipeline_version,
        latency_seconds=perf_counter() - started,
        patient_experiences=observations,
        patient_experience_citations=experience_citations,
        experience_metadata={
            "experience_retrieval_run": request.experience_query_reason
            in {"experience_requested", "unavailable"},
            "experience_query_reason": request.experience_query_reason,
            "experience_evidence_count": len(request.patient_experience_evidence),
            "experience_source_count": len(
                {row.passage.source_name for row in request.patient_experience_evidence}
            ),
            "experience_observation_count": len(observations),
            "experience_grounding_status": experience_status,
        },
    )
