"""Deterministic section and sentence based chunking without model dependencies."""

import hashlib
import re
from copy import deepcopy
from dataclasses import dataclass

from trustmed.retrieval.config import ChunkingConfig
from trustmed.schemas import Chunk, Document

CHUNKING_VERSION = "section-sentence-v1"
# Case-sensitive hints work even when extraction has flattened all line breaks.
_STRUCTURAL = [
    "IMPORTANT WARNING:",
    "Other uses for this medicine",
    "In case of emergency/overdose",
    "Brand names of combination products",
    "Brand names",
    "Causes",
    "Symptoms",
    "Exams and Tests",
    "Treatment",
    "Support Groups",
    "Outlook (Prognosis)",
    "When to Contact a Medical Professional",
    "Alternative Names",
    "Patient Instructions",
    "References",
]
_QUESTIONS = re.compile(
    r"\b(?:What|How|Who|Why|Can|When|Where|Which|Should|Is|Are|Do|Does)"
    r"\b[^.?!\n]{0,150}\?"
)
_HINTS = re.compile(
    r"(?<!\w)(?:" + "|".join(re.escape(h) for h in _STRUCTURAL) + r")(?!\w)"
    r"(?=\s+[A-Z]|$)"
)
# Conservative sentence boundaries, preserving decimals, URLs and common abbreviations.
_SENTENCE_END = re.compile(r'(?<=[.!?])\s+(?=[A-Z0-9"\u201c])')
_ABBREVIATION = re.compile(r"\b(?:Dr|Mr|Mrs|Ms|Prof|vs|etc|e\.g|i\.e|al)\.$", re.I)


def normalize(text: str) -> str:
    return " ".join(text.split())


def word_count(text: str) -> int:
    return len(text.split())


@dataclass
class Section:
    title: str | None
    body: str


def detect_sections(text: str) -> list[Section]:
    """Use bounded questions, common inline headings, and short standalone title lines.

    No arbitrary title-case sequences are inferred from flattened prose. Duplicate
    headings (e.g. a retained table of contents) remain source text, never deleted.
    """
    candidates = [(m.start(), m.end()) for m in _QUESTIONS.finditer(text)]
    candidates += [(m.start(), m.end()) for m in _HINTS.finditer(text)]
    for match in re.finditer(r"(?m)^[ \t]*(\S[^\n]{0,95})[ \t]*$", text):
        heading = match.group(1).strip()
        words = heading.rstrip(":").split()
        if 1 <= len(words) <= 10 and not re.search(r"[.!?]$", heading):
            if heading.endswith(":") or heading.isupper() or heading.istitle():
                candidates.append((match.start(1), match.start(1) + len(heading)))
    # Uppercase subheadings in flattened encyclopedia text.
    candidates += [
        (m.start(), m.end())
        for m in re.finditer(r"\b[A-Z]{2,}(?:[ ]+[A-Z]{2,}){1,9}(?![a-z])(?=\s+[A-Z][a-z]|$)", text)
    ]
    boundaries = []
    for start, end in sorted(candidates, key=lambda span: (span[0], -span[1])):
        if not boundaries or start >= boundaries[-1][1]:
            boundaries.append((start, end))
    if not boundaries:
        return [Section(None, normalize(text))]
    sections = []
    if normalize(text[: boundaries[0][0]]):
        sections.append(Section(None, normalize(text[: boundaries[0][0]])))
    for index, (start, end) in enumerate(boundaries):
        stop = boundaries[index + 1][0] if index + 1 < len(boundaries) else len(text)
        sections.append(Section(normalize(text[start:end]), normalize(text[end:stop])))
    return sections


def sentences(text: str) -> list[str]:
    """Lightweight splitter; medical decimals and source casing remain unchanged."""
    output = []
    start = 0
    for match in _SENTENCE_END.finditer(text):
        if not _ABBREVIATION.search(text[start : match.start()]):
            output.append(text[start : match.start()].strip())
            start = match.end()
    if text[start:].strip():
        output.append(text[start:].strip())
    return output


def _split_section(section: Section, config: ChunkingConfig) -> list[str]:
    heading = section.title or ""
    full = normalize(f"{heading} {section.body}")
    if word_count(full) <= config.max_words:
        return [full] if full else []
    units = sentences(section.body)
    if not units:
        return [full]
    heading_words = word_count(heading)
    groups: list[list[str]] = []
    current: list[str] = []
    size = heading_words
    for unit in units:
        length = word_count(unit)
        if current and size + length > config.max_words:
            groups.append(current)
            current = []
            size = heading_words
        current.append(unit)
        size += length
        if size >= config.target_words:
            groups.append(current)
            current = []
            size = heading_words
    if current:
        # Prefer merging a small tail, then move whole sentences from its predecessor.
        if groups and sum(map(word_count, current)) + heading_words < config.min_words:
            previous = groups[-1]
            if sum(map(word_count, previous + current)) + heading_words <= config.max_words:
                previous.extend(current)
                current = []
            else:
                while len(previous) > 1:
                    moved = word_count(previous[-1])
                    tail_size = sum(map(word_count, current)) + heading_words
                    previous_size = sum(map(word_count, previous)) + heading_words
                    if tail_size >= config.min_words or previous_size - moved < config.min_words:
                        break
                    if tail_size + moved > config.max_words:
                        break
                    current.insert(0, previous.pop())
        if current:
            groups.append(current)
    output = []
    for index, group in enumerate(groups):
        overlap: list[str] = []
        available = config.max_words - heading_words - sum(map(word_count, group))
        budget = min(config.overlap_words, available)
        if index and budget > 0:
            for unit in reversed(groups[index - 1]):
                if sum(map(word_count, overlap)) + word_count(unit) > budget:
                    break
                overlap.insert(0, unit)
        output.append(normalize(" ".join([heading, *overlap, *group])))
    return output


def chunk_document(document: Document, config: ChunkingConfig | None = None) -> list[Chunk]:
    config = config or ChunkingConfig()
    if word_count(document.raw_text) <= config.max_words or not config.preserve_sections:
        sections = [Section(None, normalize(document.raw_text))]
    else:
        sections = detect_sections(document.raw_text)
    # Merge tiny adjacent sections when possible; preserve every heading in the text.
    merged: list[Section] = []
    for section in sections:
        if merged:
            previous = merged[-1]
            prev_text = normalize(f"{previous.title or ''} {previous.body}")
            text = normalize(f"{section.title or ''} {section.body}")
            if word_count(prev_text) < config.min_words or word_count(text) < config.min_words:
                if word_count(prev_text) + word_count(text) <= config.target_words:
                    # Keep headings in source order in the body, rather than relocating them.
                    merged[-1] = Section(None, normalize(f"{prev_text} {text}"))
                    continue
        merged.append(section)
    chunks = []
    for section in merged:
        for text in _split_section(section, config):
            index = len(chunks)
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
            identifier = hashlib.sha256(
                f"{document.document_id}:{index}:{digest}".encode("utf-8")
            ).hexdigest()
            labels = [s.title for s in detect_sections(text) if s.title]
            section_title = section.title or (" / ".join(labels) if labels else None)
            metadata = deepcopy(document.metadata)
            metadata.update(
                {
                    "section_title": section_title,
                    "word_count": word_count(text),
                    "char_count": len(text),
                    "chunking_version": CHUNKING_VERSION,
                    "content_hash": digest,
                    "original_document_content_hash": document.metadata.get(
                        "original_document_content_hash", document.content_hash
                    ),
                    "parent_document_content_hash": document.content_hash,
                    "chunking_config": config.model_dump(),
                    "oversized_sentence": word_count(text) > config.max_words,
                }
            )
            chunks.append(
                Chunk(
                    chunk_id="chunk-" + identifier,
                    document_id=document.document_id,
                    text=text,
                    source_name=document.source_name,
                    source_type=document.source_type,
                    title=document.title,
                    url=document.url,
                    published_at=document.published_at,
                    retrieved_at=document.retrieved_at,
                    chunk_index=index,
                    evidence_kind=document.metadata.get("evidence_kind"),
                    metadata=metadata,
                )
            )
    return chunks
