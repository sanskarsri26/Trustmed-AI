"""Offline benchmark orchestration and annotation-aware scoring, using only stdlib.

This is a research evaluator, not an online medical specialist or an LLM judge.
Reference answers and relevance judgments never cross the adapter boundary.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
import re
import statistics
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Callable

DATASETS = {"healthsearchqa", "pubmedqa", "medqa", "medmcqa", "curated", "synthetic"}
SOURCE_TYPES = {"authoritative_medical", "patient_experience"}


def read_records(path: str | Path) -> list[dict]:
    """Read canonical JSONL without silently dropping invalid rows."""
    rows = []
    for number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError("record must be an object")
        except (ValueError, TypeError) as exc:
            raise ValueError(f"{path}: invalid record at line {number}: {exc}") from exc
        rows.append(row)
    return rows


def write_records(rows: list[dict], path: str | Path) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("".join(json.dumps(r, allow_nan=False) + "\n" for r in rows), encoding="utf-8")


def fingerprint(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()
    ).hexdigest()


def _text(value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("expected a nonempty string")
    return value.strip()


def _number(value: Any, low: float = 0, high: float = math.inf) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("expected a finite number")
    if not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"number must be finite and between {low} and {high}")
    return float(value)


def _bool(value: Any) -> bool:
    if not isinstance(value, bool):
        raise ValueError("expected a boolean")
    return value


def _ids(values: Any) -> list[str]:
    if not isinstance(values, list):
        raise ValueError("expected a list of identifiers")
    result = [_text(v) for v in values]
    if len(set(result)) != len(result):
        raise ValueError("duplicate identifiers")
    return result


def validate_questions(questions: list[dict]) -> None:
    if not questions:
        raise ValueError("empty benchmark")
    seen = set()
    texts = set()
    for q in questions:
        key = _text(q.get("id"))
        normalized = " ".join(_text(q.get("question")).casefold().split())
        if key in seen or normalized in texts:
            raise ValueError("duplicate question ID or normalized question text")
        seen.add(key)
        texts.add(normalized)
        if q.get("dataset") not in DATASETS:
            raise ValueError("unknown benchmark dataset")
        _text(q.get("split"))
        _text(q.get("source"))
        if q.get("relevant_document_ids") is not None:
            if not _ids(q["relevant_document_ids"]):
                raise ValueError("use null for absent relevance judgments")
        if q.get("label") is not None:
            _text(q["label"])
        options = q.get("options", {})
        if not isinstance(options, dict):
            raise ValueError("options must be an object")
        for key, value in options.items():
            _text(key)
            _text(value)
        if options and q.get("label") not in options:
            raise ValueError("gold option label is missing from options")
