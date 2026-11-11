"""Exact-span extraction with an optional BC5CDR pipeline."""

import hashlib
import json
import re
from pathlib import Path

import yaml
from pydantic import BaseModel

from trustmed.schemas.entity import EntityType

VERSION = "1"
TYPES = {
    "labs": EntityType.LABORATORY_TEST,
    "conditions": EntityType.MEDICAL_CONDITION,
    "drugs": EntityType.TREATMENT_OR_INTERVENTION,
    "findings": EntityType.CLINICAL_FINDING,
}


def stable_id(*parts):
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()


class EntityMention(BaseModel):
    mention_id: str
    chunk_id: str
    document_id: str
    text: str
    start_char: int
    end_char: int
    raw_label: str
    mapped_entity_type: EntityType | None
    extractor: str
    version: str


def extract(chunks, config, nlp=None, batch_size=32):
    lexicon = yaml.safe_load(Path(config).read_text(encoding="utf-8-sig"))
    version = stable_id(VERSION, lexicon)
    patterns = [
        (label, re.compile(r"(?<!\w)" + re.escape(term) + r"(?!\w)", re.I))
        for label, terms in lexicon.items()
        for term in terms
        if term.strip()
    ]
    chunks = list(chunks)
    docs = (
        nlp.pipe((chunk.text for chunk in chunks), batch_size=batch_size)
        if nlp is not None
        else (None for _ in chunks)
    )
    for chunk, doc in zip(chunks, docs, strict=True):
        spans = [
            (match.start(), match.end(), label, TYPES[label], "lexicon", version)
            for label, pattern in patterns
            for match in pattern.finditer(chunk.text)
        ]
        if doc is not None:
            for ent in doc.ents:
                kind = {"DISEASE": TYPES["conditions"], "CHEMICAL": None}.get(ent.label_)
                spans.append(
                    (ent.start_char, ent.end_char, ent.label_, kind, "bc5cdr", nlp.meta["version"])
                )
        kept = []
        for start, end, label, kind, source, revision in sorted(
            spans, key=lambda span: (span[4] != "lexicon", span[0] - span[1], span[0], span[2])
        ):
            if any(start < right and end > left for left, right in kept):
                continue
            kept.append((start, end))
            surface = chunk.text[start:end]
            yield EntityMention(
                mention_id=stable_id(
                    chunk.chunk_id, start, end, surface.casefold(), source, revision
                ),
                chunk_id=chunk.chunk_id,
                document_id=chunk.document_id,
                text=surface,
                start_char=start,
                end_char=end,
                raw_label=label,
                mapped_entity_type=kind,
                extractor=source,
                version=revision,
            )
