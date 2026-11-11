import argparse
import json
from pathlib import Path

import numpy as np
import pytest

from scripts.run_validation_benchmark import (
    run,
    section_evaluation,
    section_id,
    validate_snapshot,
    verify_review,
)
from trustmed.evaluation.benchmark_agent import EvaluationAgent, fingerprint, write_records
from trustmed.evaluation.provenance import file_sha256
from trustmed.evaluation.releases import ReleaseQuestion, freeze_release, verify_release
from trustmed.evaluation.section_metrics import UNSECTIONED
from trustmed.preprocessing.chunking import chunk_document
from trustmed.retrieval.dense import DenseRetriever


def question(split, **changes):
    return ReleaseQuestion.model_validate(
        {
            "id": split,
            "question": f"{split} fixture question?",
            "dataset": "curated",
            "split": split,
            "source": "fixture",
            "domain": "lab",
            "review_status": "reviewed",
            "judgment_version": "fixture",
            "relevant_document_ids": ["d1"],
            "relevant_sections": [{"document_id": "d1", "section_title": "Parent / Child"}],
            **changes,
        }
    )


def test_grades_survive_bridge_and_reject_invalid_labels():
    q = question("validation", relevance_grades={"d1": 2})
    assert q.benchmark_record()["relevance_grades"] == {"d1": 2}
    for grades in ({"other": 1}, {"d1": 0}, {"d1": True}, {"d1": 1.5}):
        with pytest.raises(ValueError):
            question("validation", relevance_grades=grades)
    with pytest.raises(ValueError, match="Section grades"):
        question(
            "validation",
            relevant_sections=[
                {"document_id": "d1", "section_title": "A", "grade": 2},
                {"document_id": "d1", "section_title": "B"},
            ],
        )


def test_sections_preserve_paths_deduplicate_and_include_failures():
    rows = [
        question(
            "validation",
            relevant_sections=[
                {"document_id": "d1", "section_title": "Parent / Child", "grade": 2},
            ],
        )
    ]
    corpus = [{"document_id": "d1", "raw_text": "fixture context"}]
    predictions = [
        {
            "question_id": "validation",
            "system": "ok",
            "corpus_sha256": fingerprint(corpus),
            "evidence": [
                {"document_id": "other", "metadata": {"section_title": "Parent / Child"}},
                {"document_id": "d1", "metadata": {"section_title": "Parent / Child"}},
                {"document_id": "d1", "metadata": {"section_title": "Parent / Child"}},
            ],
        },
        {
            "question_id": "validation",
            "system": "failed",
            "error": "RuntimeError",
            "corpus_sha256": fingerprint(corpus),
        },
    ]
    qs, report = section_evaluation(rows, predictions, corpus, EvaluationAgent((1, 3), 573, 10))
    assert qs[0]["relevance_grades"] == {section_id("d1", "Parent / Child"): 2}
    groups = {g["system"]: g["retrieval_views"] for g in report["groups"]}
    assert groups["ok"]["all_queries"]["reciprocal_rank_observed"] == 0.5
    assert groups["ok"]["all_queries"]["recall@3"] == 1
    assert groups["ok"]["all_queries"]["precision@3"] == pytest.approx(1 / 3)
    assert groups["failed"]["all_queries"]["recall@3"] == 0
    assert groups["failed"]["failure_rate"] == 1


def test_unsectioned_source_evidence_is_scored(make_document):
    doc = make_document("A short source with useful evidence and no detected headings.")
    chunk = chunk_document(doc)[0]
    assert chunk.metadata["section_title"] is None
    row = question(
        "validation",
        relevant_sections=[{"document_id": "d1", "section_title": UNSECTIONED, "grade": 2}],
    )
    validate_snapshot([row], [doc], [chunk])
    corpus = [doc.model_dump(mode="json")]
    predictions = [
        {
            "question_id": "validation",
            "system": "fixture",
            "corpus_sha256": fingerprint(corpus),
            "evidence": [{"document_id": "d1", "metadata": {"section_title": None}}],
        }
    ]
    _, report = section_evaluation([row], predictions, corpus, EvaluationAgent((1,), 573, 0))
    scores = report["groups"][0]["retrieval_views"]["all_queries"]
    assert scores["precision@1"] == scores["recall@1"] == scores["ndcg@1"] == 1


def test_validation_run_never_encodes_test_and_records_provenance(
    tmp_path, make_document, monkeypatch
):
    doc = make_document("A controlled fixture context unrelated to benchmark prompts.")
    chunk = chunk_document(doc)[0]
    chunk.metadata["section_title"] = "Parent / Child"
    corpus_path, chunks_path = tmp_path / "corpus.jsonl", tmp_path / "chunks.jsonl"
    write_records([doc.model_dump(mode="json")], corpus_path)
    write_records([chunk.model_dump(mode="json")], chunks_path)
    release = tmp_path / "v2"
    release.mkdir()
    for split in ("dev", "validation", "test"):
        write_records([question(split).model_dump(mode="json")], release / f"{split}.jsonl")
    review = {
        "reviewer": "offline fixture",
        "method": "test fixture; not a real review",
        "corpus_sha256": file_sha256(corpus_path),
        "chunks_sha256": file_sha256(chunks_path),
        "questions": {
            "validation": {
                "status": "reviewed",
                "rationale": "fixture",
                "evidence": ["fixture"],
                "unresolved_disputes": [],
            }
        },
    }
    review_path = release / "review.json"
    review_path.write_text(json.dumps(review))
    freeze_release(release, "v2")
    calls = []

    class Encoder:
        info = {"model_name": "fixture", "resolved_revision": "fixture"}

        def encode_document(self, texts, **kwargs):
            return np.ones((len(texts), 2))

        def encode_query(self, texts, **kwargs):
            calls.extend(texts)
            return np.ones((len(texts), 2))

    class OfflineDense(DenseRetriever):
        def __init__(self, chunks, config):
            super().__init__(chunks, config, encoder=Encoder())

    monkeypatch.setattr("trustmed.retrieval.dense.DenseRetriever", OfflineDense)
    args = argparse.Namespace(
        release=release,
        corpus=corpus_path,
        chunks=chunks_path,
        config=Path("configs/retrieval.yaml"),
        embeddings=None,
        seed=573,
        bootstrap_samples=10,
        output=tmp_path / "result",
    )
    assert run(args) == 0
    assert calls == ["validation fixture question?", "validation fixture question?"]
    report = json.loads((args.output / "report.json").read_text())
    assert report["release_leakage"]["status"] == "PASS"
    assert {g["split"] for g in report["groups"]} == {"validation"}
    assert len(report["paired_deltas"]) == 30
    assert report["source_revision"]
    assert report["benchmark_inputs"][str(corpus_path)] == file_sha256(corpus_path)
    assert (args.output / "source/src/trustmed/evaluation/releases.py").is_file()
    assert len(report["sections"]["groups"]) == 3
    # Snapshot mismatch, absent section, and edits to the frozen audit all block scoring.
    with pytest.raises(ValueError, match="different corpus"):
        verify_review(
            release,
            report["evaluation_release"],
            [question("validation")],
            chunks_path,
            chunks_path,
        )
    with pytest.raises(ValueError, match="section absent"):
        validate_snapshot(
            [
                question(
                    "validation",
                    relevant_sections=[
                        {"document_id": "d1", "section_title": "Missing"},
                    ],
                )
            ],
            [doc],
            [chunk],
        )
    review_path.write_text("{}")
    with pytest.raises(ValueError, match="changed"):
        verify_release(release)
