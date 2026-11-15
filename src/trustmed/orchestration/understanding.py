"""Deterministic intent recognition over curated terminology."""

from enum import StrEnum

from pydantic import BaseModel

from trustmed.schemas.common import AgentType
from trustmed.schemas.entity import EntityType
from trustmed.terminology.extraction import stable_id
from trustmed.terminology.query_matching import normalize_query, resolve_aliases


class Intent(StrEnum):
    DRUG = "DRUG_INFORMATION"
    CLINICAL = "SYMPTOM_OR_CONDITION"
    LAB = "LAB_OR_TEST"
    MIXED = "MIXED_MEDICAL"
    UNKNOWN = "UNKNOWN"


TYPE_INTENT = {
    EntityType.TREATMENT_OR_INTERVENTION: Intent.DRUG,
    EntityType.MEDICAL_CONDITION: Intent.CLINICAL,
    EntityType.CLINICAL_FINDING: Intent.CLINICAL,
    EntityType.LABORATORY_TEST: Intent.LAB,
}
AGENTS = {
    Intent.DRUG: AgentType.DRUG,
    Intent.CLINICAL: AgentType.CLINICAL,
    Intent.LAB: AgentType.LAB,
}
CUES = {
    Intent.DRUG: ("side effects", "medication", "medications", "drug", "drugs"),
    Intent.CLINICAL: ("symptom", "symptoms"),
    Intent.LAB: ("blood test", "lab test", "lab results"),
}


class ResolvedConcept(BaseModel):
    entity_id: str
    canonical_name: str
    entity_type: EntityType
    terminology_system: str
    terminology_id: str


class QueryUnderstanding(BaseModel):
    raw_query: str
    normalized_query: str
    resolved_entities: list[ResolvedConcept]
    intent_labels: list[Intent]
    retrieval_cues: list[str]
    agent_candidates: list[AgentType]
    rule: str
    warnings: list[str]


def understand(query, terminology):
    aliases = {}
    concepts = {}
    for (kind, alias), (system, candidate) in terminology.concepts.items():
        code = str(candidate["id"])
        release = candidate.get("concept_release", terminology.release)
        ident = stable_id(kind, system, release, candidate["id"])
        aliases.setdefault(ident, set()).update((alias, candidate["name"]))
        concepts[ident] = ResolvedConcept(
            entity_id=ident,
            canonical_name=candidate["name"],
            entity_type=kind,
            terminology_system=system,
            terminology_id=code,
        )
    resolved = [concepts[ident] for ident in resolve_aliases(query, aliases.items())]
    cues = [
        (intent, phrase)
        for intent, phrases in CUES.items()
        for phrase in resolve_aliases(query, ((phrase, (phrase,)) for phrase in phrases))
    ]
    intents = {TYPE_INTENT[row.entity_type] for row in resolved if row.entity_type in TYPE_INTENT}
    if resolved:
        intents.update(intent for intent, _ in cues)
    labels = [intent for intent in AGENTS if intent in intents]
    warnings = []
    insulin_aliases = [
        alias
        for (kind, alias) in terminology.concepts
        if kind == EntityType.TREATMENT_OR_INTERVENTION and alias.startswith("insulin ")
    ]
    insulin_mentions = resolve_aliases(
        query, (("bare", ("insulin",)), ("qualified", insulin_aliases))
    )
    if "bare" in insulin_mentions:
        warnings.append("Bare insulin has no curated concept match.")
    return QueryUnderstanding(
        raw_query=query,
        normalized_query=normalize_query(query),
        resolved_entities=resolved,
        intent_labels=[*labels, Intent.MIXED] if len(labels) > 1 else labels or [Intent.UNKNOWN],
        retrieval_cues=[phrase for _, phrase in cues],
        agent_candidates=[AGENTS[intent] for intent in labels],
        rule="curated_entity_and_phrase" if labels else "unknown",
        warnings=warnings,
    )
