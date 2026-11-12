"""Evidence selection and structured observations for the three specialist roles."""

from trustmed.schemas.agent import AgentResponse, SpecialistObservation
from trustmed.schemas.common import AgentType
from trustmed.schemas.entity import Entity, EntityType
from trustmed.terminology.query_matching import resolve_aliases

ROLE_TYPES = {
    AgentType.DRUG: {EntityType.TREATMENT_OR_INTERVENTION},
    AgentType.CLINICAL: {
        EntityType.MEDICAL_CONDITION,
        EntityType.CLINICAL_FINDING,
        EntityType.PATIENT_CONTEXT,
    },
    AgentType.LAB: {EntityType.LABORATORY_TEST},
}
ROLE_RELATIONS = {
    AgentType.DRUG: {"USED_FOR", "HAS_RISK", "CONTRAINDICATED_FOR", "INTERACTS_WITH"},
    AgentType.CLINICAL: {"HAS_RISK", "HAS_FINDING"},
    AgentType.LAB: {"ASSESSES"},
}


def analyze_evidence(role, understanding, results, terminology, trace):
    kinds = ROLE_TYPES[role]
    resolved = understanding.resolved_entities
    relevant = [concept for concept in resolved if concept.entity_type in kinds]
    aliases = {}
    for (kind, alias), (system, candidate) in terminology.concepts.items():
        aliases.setdefault((kind, system, str(candidate["id"])), set()).add(alias)

    def names(concepts):
        return [
            (
                c.entity_id,
                [
                    c.canonical_name,
                    *aliases.get((c.entity_type, c.terminology_system, c.terminology_id), ()),
                ],
            )
            for c in concepts
        ]

    focus = names(relevant or resolved)
    domain = [(alias, (alias,)) for kind, alias in terminology.concepts if kind in kinds]
    ids = {c.entity_id for c in resolved}
    selected = {}
    observations = []
    for result in results:
        item = result.evidence
        if item is None or item.evidence_id in selected:
            continue
        metadata = result.metadata
        graph = metadata.get("graph_evidence", metadata if result.retriever == "graph" else {})
        endpoints = {graph.get("subject_entity_id"), graph.get("object_entity_id")}
        passage = item.passage_text
        supported = (
            graph.get("predicate") in ROLE_RELATIONS[role]
            and bool(endpoints & ids)
            and bool(graph.get("claim_id"))
            and bool(graph.get("supporting_text"))
            and graph["supporting_text"] in passage
        )
        lexical = bool(resolve_aliases(passage, focus)) and (
            bool(relevant) or bool(resolve_aliases(passage, domain))
        )
        if not (supported or lexical):
            continue
        selected[item.evidence_id] = item.model_copy(
            deep=True,
            update={"metadata": {**item.metadata, **metadata, "retrieval_rank": result.rank}},
        )
        observations.append(
            SpecialistObservation(
                observation_type="stored_relationship" if supported else "source_passage",
                text=graph["supporting_text"] if supported else passage,
                evidence_ids=[item.evidence_id],
                predicate=graph["predicate"] if supported else None,
                source_claim_id=graph["claim_id"] if supported else None,
                subject_entity_id=graph.get("subject_entity_id") if supported else None,
                object_entity_id=graph.get("object_entity_id") if supported else None,
            )
        )
    limitations = ["Observations quote selected sources and are limited to retrieved evidence."]
    if not selected:
        limitations.append("No retrieved evidence met the specialist's relevance criteria.")
    elif not any(row.source_claim_id for row in observations):
        limitations.append(
            "The selected passages yielded no verified graph relationship for this role."
        )
    return AgentResponse(
        agent=role,
        interpreted_query=understanding.raw_query,
        status="COMPLETED" if selected else "NO_RELEVANT_EVIDENCE",
        entities=[
            Entity(
                entity_id=c.entity_id,
                entity_type=c.entity_type,
                original_text=c.canonical_name,
                normalized_name=c.canonical_name,
                terminology_system=c.terminology_system,
                terminology_id=c.terminology_id,
            )
            for c in relevant
        ],
        evidence=list(selected.values()),
        observations=observations,
        limitations=limitations,
        metadata={
            "selection": "exact_alias_or_verified_relationship",
            "examined": len(results),
            "retrieval_trace": trace,
            "selected_evidence_ids": list(selected),
        },
    )
