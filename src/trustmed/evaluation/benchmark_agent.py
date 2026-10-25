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


def import_benchmark(
    rows: list[dict], dataset: str, split: str, source: str,
    *, limit: int | None = None, seed: int = 573,
) -> list[dict]:
    """Convert local original-release records; sample by seeded content hash order.

    MedMCQA original JSON uses 1-based cop, not the 0-based HF mirror convention.
    HealthSearchQA has questions only. No reference answers are manufactured.
    """
    if dataset not in DATASETS - {"synthetic"}:
        raise ValueError("unsupported dataset")
    converted = []
    for row in rows:
        question = _text(row.get("question", row.get("QUESTION")))
        result = {
            "id": f"{dataset}:" + fingerprint(question)[:24],
            "dataset": dataset, "split": split, "source": source,
            "question": question,
        }
        if dataset == "pubmedqa":
            label = _text(row.get("final_decision")).lower()
            if label not in {"yes", "no", "maybe"}:
                raise ValueError("PubMedQA final_decision must be yes/no/maybe")
            result["label"] = label
        elif dataset == "medqa":
            result.update(options=row["options"], label=row["answer_idx"])
        elif dataset == "medmcqa":
            cop = row.get("cop")
            if type(cop) is not int or cop not in range(1, 5):
                raise ValueError("original MedMCQA cop must be an integer from 1 to 4")
            if row.get("choice_type", "single") != "single":
                raise ValueError("only single-answer MedMCQA rows are supported")
            result.update(
                options={k: row["op" + k.lower()] for k in "ABCD"}, label="ABCD"[cop - 1]
            )
        elif dataset == "curated":
            result.update({k: v for k, v in row.items() if k not in result})
        converted.append(result)
    validate_questions(converted)
    if limit is not None:
        if limit < 1 or limit > len(converted):
            raise ValueError("limit must be positive and no greater than dataset size")
        converted = sorted(converted, key=lambda q: fingerprint([seed, q["id"]]))[:limit]
    return converted


def check_leakage(questions: list[dict], corpus: list[dict]) -> dict:
    """Block benchmark-marked documents and normalized question containment.

    This is a preflight check, not a proof against paraphrase or model pretraining leakage.
    Gold labels and benchmark contexts must also be excluded by corpus policy.
    """
    def normalize(text: str) -> str:
        return " ".join(re.findall(r"\w+", text.casefold()))

    questions_normalized = [(q["id"], normalize(q["question"])) for q in questions]
    for document in corpus:
        meta = document.get("metadata") or {}
        if meta.get("benchmark_dataset") or meta.get("evaluation_only"):
            raise ValueError("benchmark-marked material found in retrieval corpus")
        text = normalize(document.get("raw_text", document.get("text", "")))
        for key, question in questions_normalized:
            if question and question in text:
                raise ValueError(f"potential benchmark leakage: {key}")
    return {"status": "passed", "method": "normalized_question_containment_and_metadata",
            "documents_checked": len(corpus), "corpus_sha256": fingerprint(corpus)}


def run_system(
    questions: list[dict], adapter: Callable[[dict], dict], system: str, config: dict,
    corpus: list[dict],
) -> list[dict]:
    """Run a caller-supplied pipeline. Adapter gets no gold fields or benchmark context.

    Callable wiring is local Python only; CLI never imports arbitrary plugin strings.
    All systems should record the same corpus fingerprint and base model config.
    """
    validate_questions(questions)
    leakage = check_leakage(questions, corpus)
    predictions = []
    for q in questions:
        request = {"question": q["question"], "options": dict(q.get("options", {}))}
        start = time.perf_counter()
        try:
            result = adapter(request)
            if not isinstance(result, dict):
                raise ValueError("adapter output must be an object")
            result = dict(result)
        except Exception as exc:
            # Keep failed cases in the report, with the exception class, not secret error text.
            result = {"error": type(exc).__name__}
        result.update(
            question_id=q["id"], system=system, latency_ms=(time.perf_counter() - start) * 1000,
            run_config=dict(config), corpus_sha256=leakage["corpus_sha256"],
        )
        predictions.append(result)
    return predictions


def retrieval_adapter(retriever: Any) -> Callable[[dict], dict]:
    """Wrap the existing BM25 or dense retriever without inventing an answer.

    Return full unique-document ranking for the small current corpus. Larger
    corpora should implement a bounded adapter and report observed RR honestly.
    """
    def retrieve(request: dict) -> dict:
        start = time.perf_counter()
        results = retriever.search(request["question"], top_k=max(1, len(retriever.chunks)))
        documents = []
        evidence = []
        seen = set()
        for result in results:
            if result.evidence is None:
                continue
            item = result.evidence
            evidence.append(item.model_dump(mode="json"))
            if item.document_id not in seen:
                seen.add(item.document_id)
                documents.append(item.document_id)
        return {"retrieved_document_ids": documents, "evidence": evidence,
                "evidence_ids": [e["evidence_id"] for e in evidence],
                "retrieval_ms": (time.perf_counter() - start) * 1000}

    return retrieve


def _correlation(pairs: list[tuple[float, float]]) -> float | None:
    if len(pairs) < 2:
        return None
    xs, ys = zip(*pairs)
    mx, my = statistics.mean(xs), statistics.mean(ys)
    denominator = math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))
    return sum((x - mx) * (y - my) for x, y in pairs) / denominator if denominator else None


def _ece(pairs: list[tuple[float, float]]) -> float | None:
    if not pairs:
        return None
    bins = defaultdict(list)
    for probability, correct in pairs:
        bins[min(int(probability * 10), 9)].append((probability, correct))
    return sum(
        len(bucket) / len(pairs) * abs(statistics.mean(p for p, _ in bucket)
                                      - statistics.mean(c for _, c in bucket))
        for bucket in bins.values()
    )
