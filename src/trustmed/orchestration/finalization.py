"""Bound repair and render verified claims with canonical citations."""

import re
from contextlib import nullcontext
from time import perf_counter
from typing import Literal

from pydantic import Field, ValidationError

from trustmed.ingestion.experience import CONTACT
from trustmed.latency import timed
from trustmed.orchestration.grounding import GenerationError
from trustmed.retrieval.experience import asks_about_anecdotal_causation
from trustmed.schemas.common import Contract
from trustmed.schemas.grounding import (
    ExperienceDraft,
    ExperienceObservation,
    GroundedDraft,
    SupportJudgment,
    VerifiedClaim,
)
from trustmed.trustscore.policy import EvidenceScore, score_answer
from trustmed.trustscore.scoring import AnswerTrustScore, score_claims
from trustmed.verification.grounded import UNSAFE, verify_draft

INSUFFICIENT = "The retrieved sources do not provide enough evidence to answer that part."
NO_ADDITIONAL = "The retrieved evidence does not support any additional facts for this follow-up."
RELATIONSHIP_UNESTABLISHED = "The retrieved evidence does not establish the requested relationship."
PERSONAL_DIAGNOSIS = re.compile(
    r"\b(?:(?:do|could|might|may)\s+i\s+have|"
    r"(?:does|could)\s+this\s+mean\s+i\s+have)\s+(?P<subject>[^?!.;]+)",
    re.I,
)
INFORMATION_REQUEST = re.compile(
    r"(?:(?:a|an|some|any|more|enough|simple|brief|general|detailed)\s+)*"
    r"(?:explanation|information|summary|overview|details|help|advice|examples?|sources?)\b",
    re.I,
)
EFFECT = re.compile(
    r"^(?:does|do|did|can|could|will|would|might|may) "
    r"(?P<subject>[^?]+?) (?:affect|impact|change|alter|influence|lower|raise|reduce|"
    r"increase|decrease|improve|worsen) (?P<outcome>[^?]+)\??$",
    re.IGNORECASE,
)


def _personal_diagnosis_message(query):
    match = PERSONAL_DIAGNOSIS.search(query)
    if (
        match is None
        or re.match(r"to\b", match["subject"], re.I)
        or INFORMATION_REQUEST.match(match["subject"])
    ):
        return None
    suggestion = (
        "Try asking a general question, such as “How is diabetes diagnosed?”"
        if re.search(r"\bdiabetes\b", query, re.I)
        else "Try asking a general question about the condition you want to learn about."
    )
    return (
        "I can share general medical information, but I can’t determine whether you have "
        "a condition from this chat. " + suggestion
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
    answer_kind: Literal[
        "ANSWER_WITH_FACTUAL_CLAIMS", "ABSTENTION_OR_EVIDENCE_GAP", "NO_FACTUAL_CLAIMS"
    ] = "ANSWER_WITH_FACTUAL_CLAIMS"
    answer_relevance: (
        Literal["ANSWER_RELEVANT", "PARTIALLY_RELEVANT", "ANSWER_NOT_RELEVANT", "ABSTENTION"] | None
    ) = None
    citations: list[Citation]
    trust_score: AnswerTrustScore
    trust_score_v2: EvidenceScore | None = None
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
EXPERIENCE_CLAUSE = re.compile(r"\bwhat do (?:patients|people) (?:say|report)\b", re.I)


def _experience_section(request, generator):
    if asks_about_anecdotal_causation(request.query):
        return [], [], "SKIPPED", []
    evidence = {row.evidence_id: row for row in request.patient_experience_evidence}
    if not evidence:
        status = {
            "unavailable": "UNAVAILABLE",
            "experience_requested": "NO_MATCHES",
        }.get(request.experience_query_reason, "SKIPPED")
        return [], [], status, []
    summarize = getattr(generator, "summarize_experiences", None)
    verify = getattr(generator, "verify_experience", None)
    if summarize is None or verify is None:
        return [], [], "UNAVAILABLE", []
    observations, citations, audit = [], [], []
    verification_unavailable = False
    topics = set(request.entities)
    for row in evidence.values():
        topics.update(row.passage.metadata.get("topics", []))
    topic_patterns = [re.compile(rf"\b{re.escape(topic)}\b", re.I) for topic in sorted(topics)]
    experience_clause = EXPERIENCE_CLAUSE.split(request.query, maxsplit=1)
    named_medications = [
        re.compile(rf"\b{re.escape(entity)}\b", re.I)
        for entity in request.entities
        if len(experience_clause) == 2
        and re.search(rf"\btaking\s+{re.escape(entity)}\b", experience_clause[1], re.I)
    ]
    seen, attempted = set(), set()

    def review(draft):
        nonlocal verification_unavailable
        for item in draft.observations[:2]:
            key = item.evidence_id
            identity = key, item.text
            if identity in attempted:
                continue
            attempted.add(identity)
            # Never retain invented IDs, draft text, or model rationales in the response audit.
            decision = {"evidence_id": key if key in evidence else None, "result": "UNKNOWN_ID"}
            audit.append(decision)
            if key not in evidence:
                continue
            if key in seen:
                decision["result"] = "DUPLICATE_SOURCE"
                continue
            if (
                UNSAFE.search(item.text)
                or GENERALIZATION.search(item.text)
                or CONTACT.search(item.text)
            ):
                decision["result"] = "PUBLICATION_GUARD"
                continue
            row = evidence[key]
            if any(
                not medication.search(row.passage.passage_text) for medication in named_medications
            ):
                decision["result"] = "MEDICATION_SCOPE"
                continue
            if any(
                term.search(item.text) and not term.search(row.passage.passage_text)
                for term in topic_patterns
            ):
                decision["result"] = "SOURCE_ATTRIBUTION"
                continue
            try:
                judgment = verify(item.text, row)
            except (GenerationError, ValidationError):
                decision["result"] = "VERIFICATION_UNAVAILABLE"
                verification_unavailable = True
                continue
            if judgment.state != "SUPPORTED":
                decision["result"] = judgment.state
                reason = getattr(judgment, "rationale", "")
                if isinstance(reason, str) and reason in {
                    "The passage does not explicitly support the timing or quantity.",
                    "The supporting excerpt does not establish timing or quantities.",
                    "No verbatim supporting excerpt.",
                }:
                    decision["reason"] = reason
                continue
            passage = row.passage
            if not passage.url or not passage.chunk_id:
                decision["result"] = "MISSING_CITATION_PROVENANCE"
                continue
            decision["result"] = "PUBLISHED"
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

    try:
        review(ExperienceDraft.model_validate(summarize(request)))
        repair = getattr(generator, "repair_experiences", None)
        if not observations and not verification_unavailable and audit and repair is not None:
            review(ExperienceDraft.model_validate(repair(request, audit)))
    except (GenerationError, ValidationError):
        verification_unavailable = True
    if not observations and verification_unavailable:
        return [], [], "UNAVAILABLE", audit
    status = "SUPPORTED" if observations else "NO_SUPPORTED_OBSERVATIONS"
    return observations, citations, status, audit


def finalize(request, generator, verifier, provenance, calibration=None):
    def experiences():
        return _experience_section(request, generator)

    concurrent = getattr(type(generator), "parallel_experience", None)
    if (
        concurrent
        and request.evidence
        and request.patient_experience_evidence
        and not asks_about_anecdotal_causation(request.query)
    ):
        pending = generator.parallel_experience(experiences)
    else:
        pending = nullcontext(experiences)
    with pending as collect:
        return _finalize(request, generator, verifier, provenance, calibration, collect)


def _finalize(request, generator, verifier, provenance, calibration, collect):
    started = perf_counter()
    limitations = list(request.limitations)
    start_run = getattr(generator, "start_run", None)
    if start_run is not None:
        start_run()
    model = getattr(getattr(verifier, "__self__", None), "metadata", {}).get(
        "model", type(verifier).__name__
    )
    current, attempts = [], 0
    initial = score_claims(request, current, calibration)
    archived = []
    scored = initial
    evidence_gap = False
    relationship_unestablished = False

    provider = getattr(verifier, "__self__", None)
    batch = (
        getattr(provider, "verify_many", None)
        if verifier == getattr(provider, "verify", None)
        else None
    )

    def unavailable(exc):
        limitations.append(f"Claim verification could not complete ({exc}).")
        return SupportJudgment(state="INSUFFICIENT", rationale="Verifier unavailable.")

    def judge(text, evidence):
        try:
            return verifier(text, evidence)
        except GenerationError as exc:
            return unavailable(exc)

    judgments = {}

    def judge_many(pairs):
        # A repair can repeat unchanged claims. Share only identical verifier
        # inputs within this answer; never cache a transport failure.
        keys = [
            (claim, item.evidence_id, item.passage.title, item.passage.passage_text)
            for claim, item in pairs
        ]
        missing = {key: pair for key, pair in zip(keys, pairs, strict=True) if key not in judgments}
        fresh = dict(zip(missing, batch(list(missing.values())), strict=True))
        judgments.update(
            {key: value for key, value in fresh.items() if not isinstance(value, GenerationError)}
        )
        return [judgments[key] if key in judgments else unavailable(fresh[key]) for key in keys]

    def run(feedback=()):
        draft = GroundedDraft.model_validate(generator.generate(request, feedback=feedback))
        if len({claim.claim_id for claim in draft.claims}) != len(draft.claims):
            raise GenerationError("Generated claim IDs are not unique")
        if draft.answer.strip() and not draft.claims and not draft.relationship_unestablished:
            limitations.append("Generation returned no verifiable claims.")
        return (
            verify_draft(
                request,
                draft,
                judge,
                provenance,
                model,
                verify_many=judge_many if batch is not None else None,
            ),
            bool(draft.limitations),
            draft.relationship_unestablished,
        )

    repair = timed("clinical.repair_round")(run)
    if request.evidence:
        try:
            current, evidence_gap, relationship_unestablished = run()
            initial = scored = score_claims(request, current, calibration)
            failures = [row for row in current if row.state != "SUPPORTED"]
            if failures and not relationship_unestablished:
                attempts = 1
                feedback = tuple(
                    {"claim": row.claim.text, "state": row.state, "reason": row.rationale}
                    for row in failures
                )
                repaired, repaired_gap, repaired_relationship_gap = repair(feedback)
                if repaired or repaired_relationship_gap:
                    archived = [row for row in current if row not in repaired]
                    current = repaired
                    evidence_gap = repaired_gap
                    relationship_unestablished = repaired_relationship_gap
                    scored = score_claims(request, current, calibration)
        except (GenerationError, ValidationError, ValueError) as exc:
            message = str(exc) if isinstance(exc, GenerationError) else type(exc).__name__
            limitations.append(f"Generation or verification could not complete ({message}).")

    relationship_terms = _relationship_terms(request)

    def publishable(rows):
        return [
            row
            for row in rows
            if row.state == "SUPPORTED"
            and not UNSAFE.search(row.claim.text)
            and all(term.search(row.claim.text) for term in relationship_terms)
            and (
                not request.user_asserted_relationship
                or re.search(r"\b(?:causes?|caused|causing|causal)\b", row.claim.text, re.I)
            )
        ]

    approved = publishable(current)
    relationship_unestablished |= bool(relationship_terms and not approved)
    assess = getattr(generator, "assess_answer_relevance", None)
    prior = request.prior_answer_context

    def assess_rows(rows):
        claims = [row.claim.text for row in rows]
        if prior is not None:
            return assess(request.query, claims, prior_answer=prior)
        return assess(request.query, claims)

    relevance = "ABSTENTION" if relationship_unestablished or not approved else None
    if approved and not relationship_unestablished and assess is not None:
        try:
            relevance = assess_rows(approved)
            if relevance == "ANSWER_NOT_RELEVANT" and not attempts:
                attempts = 1
                repaired, repaired_gap, repaired_relationship = repair(
                    (
                        {
                            "state": "ANSWER_NOT_RELEVANT",
                            "reason": (
                                "Find additional responsive facts in the current evidence."
                                if prior
                                else "Answer the precise question using direct passages."
                            ),
                        },
                    )
                )
                candidate = publishable(repaired)
                if candidate and not repaired_relationship:
                    relevance = assess_rows(candidate)
                    if relevance != "ANSWER_NOT_RELEVANT":
                        archived.extend(row for row in current if row not in repaired)
                        current, approved, evidence_gap = repaired, candidate, repaired_gap
                        scored = score_claims(request, current, calibration)
                else:
                    archived.extend(repaired)
        except (GenerationError, ValidationError, ValueError):
            relevance = "ANSWER_NOT_RELEVANT"
            limitations.append("Answer relevance could not be verified.")
    relevance_gap = relevance == "ANSWER_NOT_RELEVANT"
    passages = {row.evidence_id: row.passage for row in request.evidence}
    citations, lines, published = {}, [], []
    for row in current:
        if relationship_unestablished or relevance_gap or row not in approved:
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
        lines.append(_personal_diagnosis_message(request.query) or RELATIONSHIP_UNESTABLISHED)
    elif prior is not None and not published:
        lines.append(NO_ADDITIONAL)
    elif (
        not lines
        or len(published) != len(current)
        or evidence_gap
        or (initial.unsupported_claim_count and len(current) < initial.factual_claim_count)
    ):
        lines.append(INSUFFICIENT)
    observations, experience_citations, experience_status, experience_audit = collect()
    experience_requested = request.experience_query_reason in {
        "experience_requested",
        "unavailable",
    }
    answer_relevance = relevance if published else "ABSTENTION"
    if experience_requested and published and not observations:
        answer_relevance = "PARTIALLY_RELEVANT"
        limitations.append(
            "The requested comparison is incomplete without supported patient reports."
        )
    if experience_status == "UNAVAILABLE":
        limitations.append("Patient-experience context was unavailable.")
        lines.append("Patient-experience sources could not be checked for this answer.")
    if experience_status == "NO_MATCHES":
        lines.append(
            "No matching anecdotes were found in the available patient-experience sources."
        )
    if experience_status == "NO_SUPPORTED_OBSERVATIONS":
        lines.append("No relevant supported anecdotes were found in the retrieved passages.")
    if observations:
        if published and experience_requested:
            lines.append(
                "The clinical sources describe documented effects. The reports below describe "
                "individual experiences and cannot establish how common those effects are."
            )
        synthetic_ids = {
            row.evidence_id
            for row in request.patient_experience_evidence
            if row.passage.source_name == "Synthetic fixture"
        }
        lines.extend(
            [
                "Patient experiences (anecdotal)",
                *(
                    (
                        "Synthetic engineering fixture (fictional): "
                        if item.evidence_id in synthetic_ids
                        else "One retrieved discussion described: "
                    )
                    + f"{item.text} [{item.evidence_id}]"
                    for item in observations
                ),
                EXPERIENCE_DISCLAIMER,
            ]
        )
    if asks_about_anecdotal_causation(request.query):
        if lines == [INSUFFICIENT]:
            lines = ["The retrieved clinical sources do not establish causation for these reports."]
        lines.insert(
            0,
            "No. Individual patient reports alone cannot establish that a medication "
            "caused a reported side effect.",
        )
    answer_kind = "ANSWER_WITH_FACTUAL_CLAIMS"
    if not published:
        if (
            relationship_unestablished
            or prior is not None
            or relevance_gap
            or evidence_gap
            or not request.evidence
            or current
        ):
            answer_kind = "ABSTENTION_OR_EVIDENCE_GAP"
            scored = scored.model_copy(update={"status": "NOT_APPLICABLE", "score_0_10": None})
        else:
            answer_kind = "NO_FACTUAL_CLAIMS"
    evidence_score = score_answer(
        request,
        current,
        published,
        observations,
        [],  # Withheld P drafts are diagnostic records, not answer composition.
        relevance,
        evidence_gap or INSUFFICIENT in lines,
        experience_status,
    )
    if experience_requested and published and not observations:
        evidence_score.scoring_notes.append(
            "The response is partially relevant. The score shown covers the clinical evidence."
        )
    return FinalAnswer(
        answer_text="\n\n".join(lines),
        answer_kind=answer_kind,
        answer_relevance=answer_relevance,
        citations=list(citations.values()),
        trust_score=scored,
        trust_score_v2=evidence_score,
        verified_claims=published,
        removed_or_repaired_claims=archived,
        initial_trust_score=initial,
        limitations=list(dict.fromkeys(limitations)),
        model_metadata=getattr(generator, "metadata", {}),
        verification_metadata={
            "model": model,
            "version": "cited-passage-v1",
            "repair_attempts": attempts,
            "relevance_judgment": relevance,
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
            "experience_evidence_ids": [
                row.evidence_id for row in request.patient_experience_evidence
            ],
            "experience_source_count": len(
                {row.passage.source_name for row in request.patient_experience_evidence}
            ),
            "experience_observation_count": len(observations),
            "experience_grounding_status": experience_status,
            "experience_decisions": experience_audit,
        },
    )
