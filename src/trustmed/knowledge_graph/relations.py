"""Extract relations from explicit affirmative sentences with normalized endpoints."""

import re

from trustmed.schemas.claim import MedicalClaim, Polarity, Relationship
from trustmed.terminology.extraction import stable_id

RULES = {
    "is used to treat": ("TreatmentOrIntervention", Relationship.USED_FOR, "MedicalCondition"),
    "is used to diagnose": ("LaboratoryTest", Relationship.ASSESSES, "MedicalCondition"),
    "can cause": ("MedicalCondition", Relationship.HAS_FINDING, "ClinicalFinding"),
}
CONDITION_GLOSS = re.compile(r"\s+\(condition in which [^().!?\n]+\)\.", re.I)


def relations(chunk, mentions, matched):
    for sentence in re.finditer(r"(?:^|(?<=[.!?])\s+)([^.!?\n]+[.!?]?)", chunk.text):
        start, end = sentence.span(1)
        raw = sentence[1]
        gloss = CONDITION_GLOSS.search(raw)
        core_end = start + gloss.start() if gloss else end
        local = sorted(
            (m for m in mentions if start <= m.start_char < m.end_char <= core_end),
            key=lambda m: m.start_char,
        )
        if len(local) != 2:
            continue
        left, right = local
        a, b = matched.get(left.mention_id), matched.get(right.mention_id)
        if not a or not b or a["entity_id"] == b["entity_id"]:
            continue
        prefix = chunk.text[start : left.start_char].strip().casefold()
        suffix = chunk.text[right.end_char : core_end].strip()
        if prefix not in ("", "the", "a", "an") or suffix not in ("", "."):
            continue
        rule = RULES.get(" ".join(chunk.text[left.end_char : right.start_char].casefold().split()))
        if rule is None:
            continue
        subject_type, predicate, target_type = rule
        if gloss and predicate != Relationship.USED_FOR:
            continue
        if (a["entity_type"], b["entity_type"]) != (subject_type, target_type):
            continue
        version = "2" if gloss else "1"
        claim = MedicalClaim(
            claim_id=stable_id(
                chunk.chunk_id, start, end, a["entity_id"], predicate, b["entity_id"], version
            ),
            subject_id=a["entity_id"],
            target_id=b["entity_id"],
            relationship=predicate,
            polarity=Polarity.POSITIVE,
            evidence_ids=[chunk.chunk_id],
        )
        yield {
            **claim.model_dump(
                mode="json",
                include={"claim_id", "subject_id", "target_id", "relationship", "polarity"},
            ),
            "chunk_id": chunk.chunk_id,
            "start_char": start,
            "end_char": end,
            "sentence": raw,
            "extractor": "explicit_sentence",
            "version": version,
        }
