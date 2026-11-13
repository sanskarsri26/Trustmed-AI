"""Build auditable entity and relation records from existing corpus chunks."""

from collections import defaultdict

from trustmed.knowledge_graph.relations import relations
from trustmed.schemas.common import SourceType
from trustmed.schemas.entity import Entity, EntityType
from trustmed.terminology.extraction import stable_id


def build_records(chunks, mentions, terminology=None):
    chunks = list(chunks)
    excluded = {
        chunk.chunk_id
        for chunk in chunks
        if getattr(chunk, "source_type", None) == SourceType.PATIENT_EXPERIENCE
    }
    grouped = defaultdict(list)
    matched = {}
    result = {"mentions": [], "entities": {}, "normalizations": [], "claims": []}
    for mention in mentions:
        if mention.chunk_id in excluded:
            continue
        grouped[mention.chunk_id].append(mention)
        result["mentions"].append(mention.model_dump(mode="json"))
        if terminology is None:
            continue
        normalization = terminology.normalize(mention)
        candidate = None
        entity_id = None
        if normalization["status"] == "MATCHED":
            candidate = dict(normalization["candidates"][0])
            concept_release = candidate.pop("concept_release", normalization["release"])
            kind = (
                EntityType.TREATMENT_OR_INTERVENTION
                if normalization["system"] == "RxNorm"
                else mention.mapped_entity_type
            )
            entity_id = stable_id(kind, normalization["system"], concept_release, candidate["id"])
            concept = Entity(
                entity_id=entity_id,
                entity_type=kind,
                original_text=mention.text,
                normalized_name=candidate["name"],
                terminology_system=normalization["system"],
                terminology_id=candidate["id"],
            )
            entity = {
                "entity_id": concept.entity_id,
                "entity_type": concept.entity_type.value,
                "canonical_name": concept.normalized_name,
                "system": concept.terminology_system,
                "terminology_id": concept.terminology_id,
                "release": concept_release,
                "details": candidate,
            }
            result["entities"][entity_id] = entity
            matched[mention.mention_id] = entity
        result["normalizations"].append(
            {
                "normalization_id": stable_id(
                    mention.mention_id,
                    normalization["normalizer"],
                    normalization["system"],
                    normalization["release"],
                    normalization["api_version"],
                    *(
                        ("lookup_failure", normalization["failure"])
                        if "failure" in normalization
                        else ()
                    ),
                ),
                "mention_id": mention.mention_id,
                "entity_id": entity_id,
                **{
                    key: normalization[key]
                    for key in ("system", "release", "normalizer", "status", "method")
                },
                "details": {
                    "candidates": normalization["candidates"],
                    "api_version": normalization["api_version"],
                    **({"failure": normalization["failure"]} if "failure" in normalization else {}),
                },
            }
        )
    for chunk in chunks:
        if chunk.chunk_id in excluded:
            continue
        result["claims"].extend(relations(chunk, grouped[chunk.chunk_id], matched))
    result["entities"] = list(result["entities"].values())
    return result
