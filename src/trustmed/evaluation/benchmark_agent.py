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

DATASETS = {"healthsearchqa", "pubmedqa", "medqa", "medmcqa", "nfcorpus", "curated", "synthetic"}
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
    output.write_text(
        "".join(json.dumps(r, allow_nan=False) + "\n" for r in rows), encoding="utf-8"
    )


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
        if q.get("relevance_grades") is not None:
            grades = q["relevance_grades"]
            if not isinstance(grades, dict) or not grades:
                raise ValueError("relevance grades must be a nonempty document-ID map")
            if any(type(grade) is not int or grade < 1 for grade in grades.values()):
                raise ValueError("relevance grades must be positive integers")
            if {_text(key) for key in grades} != set(q.get("relevant_document_ids") or []):
                raise ValueError("relevance grades must match relevant document IDs")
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
    rows: list[dict],
    dataset: str,
    split: str,
    source: str,
    *,
    limit: int | None = None,
    seed: int = 573,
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
            "dataset": dataset,
            "split": split,
            "source": source,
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
            result.update(options={k: row["op" + k.lower()] for k in "ABCD"}, label="ABCD"[cop - 1])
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

    findings = []
    normalized_questions = [
        (q["id"], normalized)
        for q in questions
        if (
            (len((normalized := normalize(q["question"]))) >= 20 and len(normalized.split()) >= 4)
            or (q["question"].rstrip().endswith("?") and len(normalized.split()) >= 3)
        )
    ]
    for document in corpus:
        meta = document.get("metadata") or {}
        raw = document.get("raw_text", document.get("text", ""))
        if (
            "question" in document
            and any(
                k in document for k in ("answer", "answer_idx", "final_decision", "gold_answer")
            )
        ) or re.search(r"(?i)\b(?:benchmark answer key|gold answer|answer key)\s*:", raw):
            raise ValueError("FAIL: answer-key/benchmark record contamination")
        if any(
            meta.get(k)
            for k in (
                "benchmark_dataset",
                "evaluation_only",
                "answer_key",
                "gold_answer",
                "benchmark_rationale",
            )
        ):
            raise ValueError("FAIL: benchmark-marked material found in retrieval corpus")
        text = normalize(document.get("raw_text", document.get("text", "")))
        for question_id, question in normalized_questions:
            if question and question in text:
                findings.append(
                    {
                        "severity": "REVIEW",
                        "question_id": question_id,
                        "document_id": document.get("document_id"),
                        "reason": "Exact question overlap; inspect FAQ/source context",
                    }
                )
    return {
        "status": "REVIEW" if findings else "PASS",
        "findings": findings,
        "counts": {"PASS": 0 if findings else 1, "REVIEW": len(findings), "FAIL": 0},
        "documents_checked": len(corpus),
        "corpus_sha256": fingerprint(corpus),
    }


def run_system(
    questions: list[dict],
    adapter: Callable[[dict], dict],
    system: str,
    config: dict,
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
            question_id=q["id"],
            system=system,
            latency_ms=(time.perf_counter() - start) * 1000,
            run_config=dict(config),
            corpus_sha256=leakage["corpus_sha256"],
        )
        predictions.append(result)
    return predictions


def retrieval_adapter(
    retriever: Any, *, max_chunks: int | None = None, evidence_limit: int | None = None
) -> Callable[[dict], dict]:
    """Wrap the existing BM25 or dense retriever without inventing an answer.

    Return full unique-document ranking for the small current corpus. Larger
    corpora should implement a bounded adapter and report observed RR honestly.
    """

    if max_chunks is not None and max_chunks < 1:
        raise ValueError("max_chunks must be positive")
    if evidence_limit is not None and evidence_limit < 0:
        raise ValueError("evidence_limit must be nonnegative")

    def retrieve(request: dict) -> dict:
        start = time.perf_counter()
        depth = min(len(retriever.chunks), max_chunks or len(retriever.chunks))
        results = retriever.search(request["question"], top_k=max(1, depth))
        documents = []
        evidence = []
        seen = set()
        for result in results:
            if result.evidence is None:
                continue
            item = result.evidence
            if evidence_limit is None or len(evidence) < evidence_limit:
                evidence.append(item.model_dump(mode="json"))
            if item.document_id not in seen:
                seen.add(item.document_id)
                documents.append(item.document_id)
        return {
            "retrieved_document_ids": documents,
            "evidence": evidence,
            "evidence_ids": [e["evidence_id"] for e in evidence],
            "ranking_depth_chunks": depth,
            "retrieval_ms": (time.perf_counter() - start) * 1000,
        }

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
        len(bucket)
        / len(pairs)
        * abs(statistics.mean(p for p, _ in bucket) - statistics.mean(c for _, c in bucket))
        for bucket in bins.values()
    )


def _score(q: dict, p: dict, ks: list[int], *, label_enabled: bool = True) -> dict[str, float]:
    scores = {"failure_rate": float(bool(p.get("error")))}
    if p.get("error"):
        if label_enabled and q.get("label") is not None:
            scores["label_accuracy"] = 0.0
        return scores
    if label_enabled and q.get("label") is not None:
        predicted = p.get("predicted_label", "")
        scores["label_accuracy"] = float(
            str(predicted).strip().casefold() == q["label"].strip().casefold()
        )
    if p.get("abstained") is not None:
        scores["abstention_rate"] = float(_bool(p["abstained"]))
        if q.get("should_abstain") is not None:
            scores["abstention_accuracy"] = float(p["abstained"] == _bool(q["should_abstain"]))
    if q.get("has_conflict") is not None and p.get("conflict_detected") is not None:
        scores["conflict_accuracy"] = float(
            _bool(q["has_conflict"]) == _bool(p["conflict_detected"])
        )
    ranked = _ids(p.get("retrieved_document_ids", []))
    if q.get("relevant_document_ids") is not None and "retrieved_document_ids" in p:
        relevant = set(q["relevant_document_ids"])
        for k in ks:
            hits = len(set(ranked[:k]) & relevant)
            scores[f"precision@{k}"] = hits / k
            scores[f"recall@{k}"] = hits / len(relevant)
            scores[f"hit@{k}"] = float(hits > 0)
            correct = 0
            precision_sum = 0.0
            for rank, document_id in enumerate(ranked[:k], 1):
                if document_id in relevant:
                    correct += 1
                    precision_sum += correct / rank
            scores[f"map@{k}"] = precision_sum / min(k, len(relevant))
            grades = q.get("relevance_grades") or {key: 1 for key in relevant}
            gains = [2 ** grades.get(document_id, 0) - 1 for document_id in ranked[:k]]
            dcg = sum(gain / math.log2(rank + 1) for rank, gain in enumerate(gains, 1))
            ideal = sorted((2**grade - 1 for grade in grades.values()), reverse=True)[:k]
            idcg = sum(gain / math.log2(rank + 1) for rank, gain in enumerate(ideal, 1))
            scores[f"ndcg@{k}"] = dcg / idcg
        # Truncated ranking cannot support an unqualified full-ranking MRR claim.
        scores["reciprocal_rank_observed"] = next(
            (1 / i for i, doc in enumerate(ranked, 1) if doc in relevant), 0.0
        )
    claims = p.get("claims")
    if claims is not None:
        claim_ids = _ids([c.get("id") for c in claims])
        for c in claims:
            _text(c.get("text"))
            _ids(c.get("citation_ids", []))
        review = p.get("review")
        if review is not None:
            _text(review.get("reviewer"))
            _text(review.get("method"))
            labels = review.get("claims")
            # Only score claim rates when the complete claim inventory is reviewed.
            if labels is not None:
                if not isinstance(labels, dict) or set(labels) != set(claim_ids):
                    raise ValueError("claim review must cover exactly the predicted claim IDs")
                allowed = {"supported", "unsupported", "contradicted", "unverifiable"}
                if not set(labels.values()) <= allowed:
                    raise ValueError("invalid claim support label")
                if claims:
                    scores["supported_claim_rate"] = sum(
                        v == "supported" for v in labels.values()
                    ) / len(claims)
                    scores["unsupported_claim_rate"] = sum(
                        v != "supported" for v in labels.values()
                    ) / len(claims)
                    scores["contradicted_claim_rate"] = sum(
                        v == "contradicted" for v in labels.values()
                    ) / len(claims)
                # Unsupported does not establish falsehood: hallucination is separately judged.
                hallucinations = review.get("hallucinated_claim_ids")
                if hallucinations is not None:
                    if not set(_ids(hallucinations)) <= set(claim_ids):
                        raise ValueError("unknown hallucinated claim ID")
                    if claims:
                        scores["hallucinated_claim_rate"] = len(hallucinations) / len(claims)
            links = {(c["id"], e) for c in claims for e in c.get("citation_ids", [])}
            reviewed_links = review.get("citation_links")
            if reviewed_links is not None:
                observed = set()
                supported_claims = set()
                correct = 0
                evidence_ids = set(_ids(p.get("evidence_ids", [])))
                for link in reviewed_links:
                    key = (_text(link.get("claim_id")), _text(link.get("evidence_id")))
                    if key in observed or key not in links:
                        raise ValueError("duplicate or unknown citation link")
                    observed.add(key)
                    supports = _bool(link.get("supports"))
                    if supports and key[1] not in evidence_ids:
                        raise ValueError("supporting citation is absent from available evidence")
                    correct += supports
                    if supports:
                        supported_claims.add(key[0])
                if observed != links:
                    raise ValueError("citation review must cover every emitted citation link")
                if links:
                    scores["citation_precision"] = correct / len(links)
                if claims:
                    scores["citation_completeness"] = len(supported_claims) / len(claims)
    review = p.get("review")
    if review is not None:
        _text(review.get("reviewer"))
        _text(review.get("method"))
        for dimension in ("correctness", "relevance", "completeness", "clarity"):
            if review.get(dimension) is not None:
                scores[f"review_{dimension}"] = _number(review[dimension], 0, 1)
        if review.get("evidence_quality") is not None:
            scores["review_evidence_quality"] = _number(review["evidence_quality"], 0, 1)
    gold_sources = q.get("source_types")
    if gold_sources is not None and p.get("source_types") is not None:
        if not gold_sources or not set(gold_sources.values()) <= SOURCE_TYPES:
            raise ValueError("invalid source-type judgments")
        if not set(p["source_types"].values()) <= SOURCE_TYPES:
            raise ValueError("invalid predicted source types")
        scores["source_type_accuracy"] = sum(
            p["source_types"].get(key) == value for key, value in gold_sources.items()
        ) / len(gold_sources)
    for key in ("latency_ms", "retrieval_ms", "input_tokens", "output_tokens"):
        if p.get(key) is not None:
            scores[key] = _number(p[key])
    for key in ("trustscore", "confidence"):
        if p.get(key) is not None:
            _number(p[key], 0, 1)
    return scores


class EvaluationAgent:
    """Score identical question grids, preserving unscored metrics and failures.

    Each system name identifies one baseline or ablation. Reports group by dataset
    and split, never pool exam accuracy with consumer-health review ratings.
    """

    def __init__(
        self, ks: tuple[int, ...] = (1, 3, 5), seed: int = 573, bootstrap_samples: int = 1000
    ):
        if not ks or any(type(k) is not int or k < 1 for k in ks):
            raise ValueError("cutoffs must be positive integers")
        if not 0 <= bootstrap_samples <= 10000:
            raise ValueError("bootstrap_samples must be between 0 and 10000")
        self.ks = sorted(set(ks))
        self.seed = seed
        self.bootstrap_samples = bootstrap_samples

    def evaluate(
        self, questions: list[dict], predictions: list[dict], corpus: list[dict] | None = None
    ) -> dict:
        validate_questions(questions)
        if not predictions:
            raise ValueError("empty prediction set")
        by_id = {q["id"]: q for q in questions}
        systems = defaultdict(dict)
        for p in predictions:
            system, key = _text(p.get("system")), _text(p.get("question_id"))
            if key not in by_id or key in systems[system]:
                raise ValueError("unknown or duplicate system/question prediction")
            systems[system][key] = p
        for system, rows in systems.items():
            if set(rows) != set(by_id):
                raise ValueError(f"{system}: every question requires a prediction or error record")
        label_enabled = {
            system: any(
                "predicted_label" in row
                or (
                    isinstance(row.get("run_config"), dict)
                    and row["run_config"].get("task") in {"answer", "classification"}
                )
                for row in rows.values()
            )
            for system, rows in systems.items()
        }
        leakage = (
            check_leakage(questions, corpus) if corpus is not None else {"status": "not_checked"}
        )
        if corpus is not None:
            for p in predictions:
                if p.get("corpus_sha256") != leakage["corpus_sha256"]:
                    raise ValueError("prediction corpus fingerprint differs or is missing")
        groups = defaultdict(list)
        for system, rows in systems.items():
            for key, p in rows.items():
                q = by_id[key]
                scores = _score(q, p, self.ks, label_enabled=label_enabled[system])
                groups[(system, q["dataset"], q["split"])].append((q, p, scores))
        report = []
        for (system, dataset, split), rows in sorted(groups.items()):
            buckets = defaultdict(list)
            confidence_pairs = []
            trust_pairs = []
            for q, p, scores in rows:
                for metric, value in scores.items():
                    buckets[metric].append(value)
                if (
                    p.get("confidence") is not None
                    and "label_accuracy" in scores
                    and not p.get("error")
                ):
                    confidence_pairs.append((p["confidence"], scores["label_accuracy"]))
                if p.get("trustscore") is not None and "review_evidence_quality" in scores:
                    trust_pairs.append((p["trustscore"], scores["review_evidence_quality"]))
            metrics = {}
            for metric, values in sorted(buckets.items()):
                estimate = statistics.mean(values)
                ci = None
                if len(values) > 1 and self.bootstrap_samples:
                    rng = random.Random(self.seed)
                    means = sorted(
                        statistics.mean(rng.choices(values, k=len(values)))
                        for _ in range(self.bootstrap_samples)
                    )
                    ci = [
                        means[int((len(means) - 1) * 0.025)],
                        means[int((len(means) - 1) * 0.975)],
                    ]
                metrics[metric] = {
                    "value": estimate,
                    "n": len(values),
                    "coverage": len(values) / len(rows),
                    "ci95": ci,
                }
            metrics["confidence_ece_10_bins"] = {
                "value": _ece(confidence_pairs),
                "n": len(confidence_pairs),
            }
            metrics["confidence_brier"] = {
                "value": statistics.mean((p - c) ** 2 for p, c in confidence_pairs)
                if confidence_pairs
                else None,
                "n": len(confidence_pairs),
            }
            metrics["trustscore_evidence_pearson"] = {
                "value": _correlation(trust_pairs),
                "n": len(trust_pairs),
            }
            if "latency_ms" in buckets:
                timings = sorted(buckets["latency_ms"])
                metrics["latency_p95_ms"] = {
                    "value": timings[math.ceil(0.95 * len(timings)) - 1],
                    "n": len(timings),
                }
            judged = [
                (q, p, scores)
                for q, p, scores in rows
                if q.get("relevant_document_ids") is not None
            ]
            success = [
                scores
                for q, p, scores in judged
                if not p.get("error") and "retrieved_document_ids" in p
            ]
            retrieval_names = (
                [f"precision@{k}" for k in self.ks]
                + [f"recall@{k}" for k in self.ks]
                + [f"hit@{k}" for k in self.ks]
                + [f"map@{k}" for k in self.ks]
                + [f"ndcg@{k}" for k in self.ks]
                + ["reciprocal_rank_observed"]
            )
            views = {
                "total_count": len(judged),
                "success_count": len(success),
                "coverage": len(success) / len(judged) if judged else None,
                "failure_rate": sum(bool(p.get("error")) for q, p, _ in judged) / len(judged)
                if judged
                else None,
                "success_only": {},
                "all_queries": {},
            }
            for name in retrieval_names:
                values = [scores[name] for scores in success if name in scores]
                views["success_only"][name] = statistics.mean(values) if values else None
                views["all_queries"][name] = sum(values) / len(judged) if judged else None
            report.append(
                {
                    "system": system,
                    "dataset": dataset,
                    "split": split,
                    "questions": len(rows),
                    "metrics": metrics,
                    "retrieval_views": views,
                }
            )
        return {
            "schema_version": 1,
            "seed": self.seed,
            "ks": self.ks,
            "bootstrap_samples": self.bootstrap_samples,
            "benchmark_sha256": fingerprint(questions),
            "predictions_sha256": fingerprint(predictions),
            "run_manifests": {
                system: [
                    {
                        "question_id": key,
                        "config": p.get("run_config"),
                        "corpus_sha256": p.get("corpus_sha256"),
                    }
                    for key, p in sorted(rows.items())
                ]
                for system, rows in sorted(systems.items())
            },
            "leakage_check": leakage,
            "groups": report,
            "per_question": [
                {
                    "system": system,
                    "question_id": key,
                    "metrics": _score(by_id[key], p, self.ks, label_enabled=label_enabled[system]),
                }
                for system, rows in sorted(systems.items())
                for key, p in sorted(rows.items())
            ],
            "limitations": [
                "Unreported metrics are unscored, never assumed to be zero or perfect.",
                "Review rates depend on reviewer accuracy and complete atomic claim inventories.",
                "HealthSearchQA supplies no gold answers or retrieval relevance judgments.",
                "TrustScore measures evidence strength; "
                "only confidence is scored as probability of correctness.",
                "Containment checks cannot establish absence of paraphrase or pretraining leakage.",
                "Bootstrap intervals describe the evaluated sample, not clinical safety.",
            ],
        }
