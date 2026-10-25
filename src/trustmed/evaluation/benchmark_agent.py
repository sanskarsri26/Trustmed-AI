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
