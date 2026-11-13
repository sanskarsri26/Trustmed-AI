"""Verify citations against canonical storage and check claim support."""

import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextvars import copy_context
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


def _verify_batch(jobs, verifier, max_workers, cache, resolved):
    pending = {}
    for key, item in jobs.items():
        if key in resolved:
            continue
        if key in cache:
            resolved[key] = cache[key]
        else:
            pending[key] = item

    def remember(key, judgment):
        resolved[key] = judgment
        if getattr(judgment, "cacheable", True):
            cache[key] = judgment

    if max_workers == 1 or len(pending) < 2:
        for key, item in pending.items():
            remember(key, verifier(key[0], item))
        return

    executor = ThreadPoolExecutor(max_workers=max_workers)
    futures = {}
    try:
        for key, item in pending.items():
            context = copy_context()
            future = executor.submit(context.run, verifier, key[0], item)
            futures[future] = key
        for future in as_completed(futures):
            remember(futures[future], future.result())
    except BaseException:
        for future in futures:
            future.cancel()
        raise
    finally:
        executor.shutdown(wait=True, cancel_futures=True)


def verify_draft(
    request,
    draft,
    verifier,
    provenance,
    verification_model,
    *,
    max_workers=1,
    judgment_cache=None,
    provenance_cache=None,
):
    from sqlalchemy.exc import SQLAlchemyError

    from trustmed.schemas.common import SourceType

    if type(max_workers) is not int or not 1 <= max_workers <= 4:
        raise ValueError("max_workers must be an integer from 1 through 4")
    judgment_cache = judgment_cache if judgment_cache is not None else {}
    provenance_cache = provenance_cache if provenance_cache is not None else {}
    evidence = {
        row.evidence_id: row
        for row in request.evidence
        if row.evidence_id.startswith("E")
        and row.passage.source_type == SourceType.AUTHORITATIVE_MEDICAL
    }
    checked = {}
    prepared = []
    jobs = {}
    for claim in draft.claims:
        base = {"claim": claim, "verification_model": verification_model}
        if UNSAFE.search(claim.text):
            prepared.append(
                VerifiedClaim(
                    **base, state="UNSUPPORTED", rationale="Output guardrail rejected this claim."
                )
            )
            continue
        if not claim.evidence_ids or set(claim.evidence_ids) - evidence.keys():
            prepared.append(
                VerifiedClaim(
                    **base, state="INSUFFICIENT", rationale="Missing or unknown citation ID."
                )
            )
            continue
        judgments = {}
        for key in dict.fromkeys(claim.evidence_ids):
            item = evidence[key]
            passage_key = item.passage.model_dump_json()
            if passage_key not in checked:
                if passage_key in provenance_cache:
                    checked[passage_key] = provenance_cache[passage_key]
                else:
                    try:
                        checked[passage_key] = provenance(item.passage)
                    except SQLAlchemyError:
                        checked[passage_key] = False
                    else:
                        provenance_cache[passage_key] = checked[passage_key]
            if not checked[passage_key]:
                break
            passage = item.passage.passage_text
            if quantities(claim.text) - quantities(passage) or any(
                re.search(assertion, claim.text, re.I) and not re.search(source, passage, re.I)
                for assertion, source in STRENGTHENING
            ):
                continue
            judgments[key] = (claim.text, item.model_dump_json())
        else:
            prepared.append((base, judgments))
            jobs.update({job_key: evidence[key] for key, job_key in judgments.items()})
            continue
        prepared.append(
            VerifiedClaim(
                **base,
                state="INSUFFICIENT",
                rationale="Citation failed canonical provenance check.",
            )
        )

    resolved = {}
    _verify_batch(jobs, verifier, max_workers, judgment_cache, resolved)
    outcomes = []
    rule_jobs = {}
    for row in prepared:
        if isinstance(row, VerifiedClaim):
            outcomes.append(row)
            continue
        base, job_keys = row
        claim = base["claim"]
        judgments = {key: resolved[job_key] for key, job_key in job_keys.items()}
        supported = [key for key, judgment in judgments.items() if judgment.state == "SUPPORTED"]
        partial = [
            key for key, judgment in judgments.items() if judgment.state == "PARTIALLY_SUPPORTED"
        ]
        conflicts = [key for key, judgment in judgments.items() if judgment.state == "CONTRADICTED"]
        if conflicts:
            state, ids = "CONTRADICTED", []
        elif supported:
            state, ids = "SUPPORTED", supported
        elif partial:
            state, ids = "PARTIALLY_SUPPORTED", partial
        elif any(judgment.state == "INSUFFICIENT" for judgment in judgments.values()):
            state, ids = "INSUFFICIENT", []
        else:
            state, ids = "UNSUPPORTED", []
        rules = {}
        for key in ids:
            item = evidence[key]
            graph = graph_provenance(item.passage)
            if graph and graph.get("claim_id") and graph.get("supporting_text"):
                sentence = graph["supporting_text"]
                rule_evidence = item.model_copy(
                    update={"passage": item.passage.model_copy(update={"passage_text": sentence})}
                )
                if not quantities(claim.text) - quantities(sentence):
                    rule_key = (claim.text, rule_evidence.model_dump_json())
                    rule_jobs[rule_key] = rule_evidence
                    rules[rule_key] = graph["claim_id"]
        outcomes.append((base, state, ids, conflicts, judgments, rules))

    _verify_batch(rule_jobs, verifier, max_workers, judgment_cache, resolved)
    results = []
    for row in outcomes:
        if isinstance(row, VerifiedClaim):
            results.append(row)
            continue
        base, state, ids, conflicts, judgments, rules = row
        results.append(
            VerifiedClaim(
                **base,
                state=state,
                verified_evidence_ids=ids,
                contradictory_evidence_ids=conflicts,
                verified_rule_ids=sorted(
                    {
                        rule_id
                        for rule_key, rule_id in rules.items()
                        if resolved[rule_key].state == "SUPPORTED"
                    }
                ),
                rationale=" ".join(
                    f"{key}: {judgment.state} ({judgment.rationale})"
                    for key, judgment in judgments.items()
                )
                or "Cited text failed quantity or language-strength checks.",
            )
        )
    return results
