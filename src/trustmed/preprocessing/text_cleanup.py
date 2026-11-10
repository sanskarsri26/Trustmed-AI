"""Conservative, deterministic layout cleanup; never rewrites medical sentences."""

import hashlib
import re
import unicodedata
from copy import deepcopy
from urllib.parse import urlsplit

from trustmed.retrieval.config import CleanupConfig
from trustmed.schemas import Document

# Repair only recognized UTF-8 sequences misdecoded as Latin-1 or Windows-1252.
# Never round-trip the whole document: correctly encoded medical Unicode stays intact.
_SYMBOLS = (
    "\u00ae\u00a9\u2122\u00b0\u00b5\u00b1\u00d7\u00f7\u2013\u2014"
    "\u2018\u2019\u201c\u201d\u2026\u2022\u2264\u2265\u2192\u00b6"
)
_REPAIRS = {}
for symbol in _SYMBOLS:
    for encoding in ("latin1", "cp1252"):
        try:
            _REPAIRS[symbol.encode("utf-8").decode(encoding)] = symbol
        except UnicodeDecodeError:
            pass

_MENU = [
    "Why is this medication prescribed?",
    "How should this medicine be used?",
    "Other uses for this medicine",
    "What special precautions should I follow?",
    "What special dietary instructions should I follow?",
    "What should I do if I forget a dose?",
    "What side effects can this medication cause?",
    "What should I know about storage and disposal of this medication?",
    "In case of emergency/overdose",
    "What other information should I know?",
    "Brand names",
    "Brand names of combination products",
]
_MENU_PATTERN = re.compile("|".join(re.escape(h) for h in sorted(_MENU, key=len, reverse=True)))
_BREADCRUMB = re.compile(
    r"^You Are Here:\s*Home\b.{0,1200}?URL of this page:\s*"
    r"(?:https?://|//)medlineplus\.gov/\S+\s*"
)
_URL_PREFIX = re.compile(r"^URL of this page:\s*(?:https?://|//)medlineplus\.gov/\S+\s*")


def repair_mojibake(text: str) -> str:
    for bad, good in sorted(_REPAIRS.items(), key=lambda pair: -len(pair[0])):
        text = text.replace(bad, good)
    return text


def _remove_duplicate_menu(text: str) -> tuple[str, bool]:
    # Require a contiguous heading-only run near the beginning AND later copies
    # of every heading. This avoids deleting lists or actual warning/instruction text.
    first = _MENU_PATTERN.search(text, 0, min(len(text), 1200))
    if first is None:
        return text, False
    labels = []
    offset = first.start()
    while match := _MENU_PATTERN.match(text, offset):
        labels.append(match.group())
        offset = match.end()
        while offset < len(text) and text[offset].isspace():
            offset += 1
    remainder = text[offset:]
    if len(labels) >= 4 and all(label in remainder for label in labels):
        return text[: first.start()] + remainder, True
    return text, False


def clean_document(document: Document, config: CleanupConfig | None = None) -> Document:
    config = config or CleanupConfig()
    if not config.enabled:
        return document.model_copy(deep=True)
    original = document.raw_text
    previous = document.metadata.get("cleanup", {})
    current_hash = hashlib.sha256(original.encode("utf-8")).hexdigest()
    if (
        isinstance(previous, dict)
        and previous.get("version") == config.version
        and previous.get("cleaned_content_hash") == current_hash
    ):
        return document.model_copy(deep=True)
    rules = []
    text = unicodedata.normalize("NFC", original)
    if text != original:
        rules.append("unicode_nfc")
    repaired = repair_mojibake(text)
    if repaired != text:
        rules.append("recognized_mojibake")
    text = " ".join(repaired.split())
    if text != repaired:
        rules.append("whitespace")
    is_medlineplus = (
        document.source_name.casefold() == "medlineplus"
        and urlsplit(document.url or "").hostname == "medlineplus.gov"
    )
    if is_medlineplus:
        # Only anchored structural prefixes; embedded source URLs in clinical text stay.
        for pattern in (_BREADCRUMB, _URL_PREFIX):
            while pattern.match(text):
                text = pattern.sub("", text, count=1)
                rules.append("medlineplus_navigation_prefix")
        text, removed_menu = _remove_duplicate_menu(text)
        if removed_menu:
            rules.append("duplicated_heading_only_menu")
        if document.title:
            pronunciation = re.compile(
                "^"
                + re.escape(document.title)
                + r"\s+pronounced as \([^)]{1,100}\)\s*"
                + r"(?=IMPORTANT WARNING:|Why is this medication prescribed\?)"
            )
            text, removed = pronunciation.subn("", text, count=1)
            if removed:
                rules.append("drug_title_pronunciation_preamble")
    text = " ".join(text.split())
    if not text:
        raise ValueError(f"Cleanup would leave document {document.document_id} empty")
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    metadata = deepcopy(document.metadata)
    metadata["original_document_content_hash"] = document.metadata.get(
        "original_document_content_hash", document.content_hash
    )
    metadata["cleanup"] = {
        "version": config.version,
        "original_content_hash": metadata["original_document_content_hash"],
        "cleaned_content_hash": digest,
        "rules_applied": list(dict.fromkeys(rules)),
    }
    return document.model_copy(
        update={"raw_text": text, "content_hash": digest, "metadata": metadata}, deep=True
    )
