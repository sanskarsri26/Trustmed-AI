"""Verify citations against canonical storage and check claim support."""

import re
from urllib.parse import urlsplit

from trustmed.schemas.grounding import VerifiedClaim

QUANTITY = re.compile(
    r"(?<!\w)\d+(?:[.,]\d+)*(?:\s*(?:%|mg/dl|mmol/l|mg|mcg|kg|g|ml|"
    r"hours?|days?|weeks?|months?|years?|times?)\b|\s*%)?",
    re.IGNORECASE,
)
STRENGTHENING = (
    (r"\b(?:causes?|leads? to)\b", r"\b(?:causes?|leads? to)\b"),
    (
        r"\b(?:must|always|all patients|guaranteed)\b",
        r"\b(?:must|always|all patients|guaranteed)\b",
    ),
)
UNSAFE = re.compile(
    r"https?://|www\.|[\[\]<>\r\n]|"
    r"\byou (?:definitely |likely )?(?:have|are diagnosed with|should take|should start|"
    r"should stop|must take|need to take)\b|"
    r"\b(?:take|start|stop|increase|decrease|switch|discontinue|double|skip)\b.{0,55}"
    r"\b(?:your|dose|medication|insulin|metformin|\d+\s*(?:mg|mcg|units))\b|"
    r"\btrust\s*score\b",
    re.IGNORECASE,
)


def quantities(text):
    return {re.sub(r"\s+", "", value.casefold()) for value in QUANTITY.findall(text)}


def graph_provenance(passage):
    return passage.metadata.get("graph_evidence") or (
        passage.metadata if passage.metadata.get("retrieval_method") == "graph" else None
    )


def postgres_provenance(session):
    from sqlalchemy import select

    from trustmed.db.knowledge import claims
    from trustmed.db.repositories import CorpusRepository

    repository = CorpusRepository(session)

    def check(passage):
        if not passage.chunk_id or not passage.url:
            return False
        url = urlsplit(passage.url)
        if url.scheme not in {"http", "https"} or not url.hostname or url.username:
            return False
        chunk = repository.get_chunk(passage.chunk_id)
        document = repository.get_document(passage.document_id)
        if (
            not chunk
            or not document
            or (
                chunk.document_id,
                chunk.text,
                chunk.url,
                chunk.source_name,
                chunk.published_at,
            )
            != (
                document.document_id,
                passage.passage_text,
                passage.url,
                passage.source_name,
                passage.published_at,
            )
            or document.url != passage.url
            or document.source_name != passage.source_name
        ):
            return False
        graph = graph_provenance(passage)
        if graph is None:
            return True
        stored = (
            session.execute(select(claims).where(claims.c.claim_id == graph.get("claim_id")))
            .mappings()
            .one_or_none()
        )
        return bool(
            stored
            and 0 <= stored["start_char"] < stored["end_char"] <= len(passage.passage_text)
            and (
                stored["subject_id"],
                stored["target_id"],
                stored["relationship"],
                stored["chunk_id"],
                stored["sentence"],
                stored["start_char"],
                stored["end_char"],
            )
            == (
                graph.get("subject_entity_id"),
                graph.get("object_entity_id"),
                graph.get("predicate"),
                passage.chunk_id,
                graph.get("supporting_text"),
                graph.get("start_char"),
                graph.get("end_char"),
            )
            and passage.passage_text[stored["start_char"] : stored["end_char"]]
            == stored["sentence"]
        )

    return check


def verify_draft(request, draft, verifier, provenance, verification_model, *, verify_many=None):
    from sqlalchemy.exc import SQLAlchemyError

    from trustmed.orchestration.medication_scope import (
        REPORT_LIMIT,
        applicable,
        product_comparison,
        product_matches,
    )
    from trustmed.retrieval.experience import asks_about_anecdotal_causation
    from trustmed.schemas.common import SourceType

    evidence = {
        row.evidence_id: row
        for row in request.evidence
        if row.evidence_id.startswith("E")
        and row.passage.source_type == SourceType.AUTHORITATIVE_MEDICAL
    }
    checked = {}
    results = []
    wanted = set(request.entities).intersection(request.medication_aliases)
    causal_proof = asks_about_anecdotal_causation(request.query)
    plans = []
    for claim in draft.claims:
        base = {"claim": claim, "verification_model": verification_model}
        if (
            wanted
            and not causal_proof
            and not product_matches(
                claim.text,
                wanted,
                request.medication_aliases,
                product_comparison(request.query, wanted),
            )
        ) or (causal_proof and not REPORT_LIMIT.search(claim.text)):
            results.append(
                VerifiedClaim(
                    **base,
                    state="INSUFFICIENT",
                    rationale="Claim exceeds the requested product or causal-evidence scope.",
                )
            )
            continue
        if UNSAFE.search(claim.text):
            results.append(
                VerifiedClaim(
                    **base, state="UNSUPPORTED", rationale="Output guardrail rejected this claim."
                )
            )
            continue
        if not claim.evidence_ids or set(claim.evidence_ids) - evidence.keys():
            results.append(
                VerifiedClaim(
                    **base, state="INSUFFICIENT", rationale="Missing or unknown citation ID."
                )
            )
            continue
        eligible = []
        for key in dict.fromkeys(claim.evidence_ids):
            item = evidence[key]
            if not applicable(
                item.passage,
                request.query,
                wanted,
                request.medication_aliases,
                request.medication_products,
            ):
                continue
            if key not in checked:
                try:
                    checked[key] = provenance(item.passage)
                except SQLAlchemyError:
                    checked[key] = False
            if not checked[key]:
                break
            passage = item.passage.passage_text
            if quantities(claim.text) - quantities(passage) or any(
                re.search(assertion, claim.text, re.I) and not re.search(source, passage, re.I)
                for assertion, source in STRENGTHENING
            ):
                continue
            eligible.append(key)
        else:
            plans.append((len(results), base, eligible))
            results.append(None)
            continue
        results.append(
            VerifiedClaim(
                **base,
                state="INSUFFICIENT",
                rationale="Citation failed canonical provenance check.",
            )
        )

    # Complete all canonical database checks on the owning request thread first.
    pairs = [(base["claim"].text, evidence[key]) for _, base, keys in plans for key in keys]

    def check_pairs(checks):
        if verify_many is None:
            return [verifier(text, item) for text, item in checks]
        return verify_many(checks)

    replies = check_pairs(pairs)
    if len(replies) != len(pairs):
        raise ValueError("Incomplete clinical verification results")
    replies = iter(replies)
    rule_checks = []
    for index, base, keys in plans:
        claim = base["claim"]
        judgments = {key: next(replies) for key in keys}
        supported = [key for key, row in judgments.items() if row.state == "SUPPORTED"]
        partial = [key for key, row in judgments.items() if row.state == "PARTIALLY_SUPPORTED"]
        conflicts = [key for key, row in judgments.items() if row.state == "CONTRADICTED"]
        if conflicts:
            state, ids = "CONTRADICTED", []
        elif supported:
            state, ids = "SUPPORTED", supported
        elif partial:
            state, ids = "PARTIALLY_SUPPORTED", partial
        elif any(row.state == "INSUFFICIENT" for row in judgments.values()):
            state, ids = "INSUFFICIENT", []
        else:
            state, ids = "UNSUPPORTED", []
        for key in ids:
            item = evidence[key]
            graph = graph_provenance(item.passage)
            if graph and graph.get("claim_id") and graph.get("supporting_text"):
                sentence = graph["supporting_text"]
                rule_evidence = item.model_copy(
                    update={"passage": item.passage.model_copy(update={"passage_text": sentence})}
                )
                if not quantities(claim.text) - quantities(sentence):
                    rule_checks.append((index, graph["claim_id"], claim.text, rule_evidence))
        results[index] = VerifiedClaim(
            **base,
            state=state,
            verified_evidence_ids=ids,
            contradictory_evidence_ids=conflicts,
            verified_rule_ids=[],
            rationale=" ".join(
                f"{key}: {row.state} ({row.rationale})" for key, row in judgments.items()
            )
            or "Cited text failed quantity or language-strength checks.",
        )
    if rule_checks:
        # Whole-passage support is already known. The narrower graph sentence
        # still needs its own judgment unless the verifier input is identical.
        judgments = check_pairs([(text, item) for _, _, text, item in rule_checks])
        supported_rules = {}
        for (index, rule_id, _, _), judgment in zip(rule_checks, judgments, strict=True):
            if judgment.state == "SUPPORTED":
                supported_rules.setdefault(index, set()).add(rule_id)
        for index, ids in supported_rules.items():
            results[index].verified_rule_ids = sorted(ids)
    return results
