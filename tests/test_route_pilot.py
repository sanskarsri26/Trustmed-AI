"""Regression checks for frozen-pilot review and scoring safeguards."""

from argparse import Namespace

import pytest

from scripts.review_route_pilot import agreement, reviewed, run, score
from scripts.run_route_pilot import proxy_route_groups
from trustmed.evaluation.benchmark_agent import read_records, write_records


def test_reviews_require_complete_integer_labels():
    expected = {"a", "b"}
    assert reviewed(
        [{"case_id": "a", "relevance": 0}, {"case_id": "b", "relevance": 2}], expected, "r"
    ) == {"a": 0, "b": 2}
    with pytest.raises(ValueError, match="every relevance"):
        reviewed(
            [{"case_id": "a", "relevance": True}, {"case_id": "b", "relevance": 1}], expected, "r"
        )
    with pytest.raises(ValueError, match="cover every"):
        reviewed([{"case_id": "a", "relevance": 1}], expected, "r")
    with pytest.raises(ValueError, match="duplicate"):
        reviewed([{"case_id": "a", "relevance": 1}] * 2, expected, "r")


def test_agreement_and_pooled_scoring():
    assert agreement({"a": 0, "b": 1}, {"a": 0, "b": 2})["disagreements"] == 1
    pool = [
        {"case_id": "a", "question_id": "q", "chunk_id": "c1", "split": "test", "route": "drug"},
        {"case_id": "b", "question_id": "q", "chunk_id": "c2", "split": "test", "route": "drug"},
    ]
    rankings = [
        {
            "question_id": "q",
            "systems": {system: ["c2", "c1"] for system in ("bm25", "dense", "hybrid")},
        }
    ]
    result = score(pool, rankings, {"a": 2, "b": 0}, 573, 0)
    group = next(
        row
        for row in result["groups"]
        if row["split"] == "test" and row["route"] == "drug" and row["system"] == "bm25"
    )
    assert group["metrics"]["precision@5"]["value"] == 0.2
    assert group["metrics"]["pooled_recall@5"]["value"] == 1
    assert group["metrics"]["reciprocal_rank_observed"]["value"] == 0.5


def test_disagreement_does_not_produce_scores(tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    pool = [
        {
            "case_id": f"c{i}",
            "question_id": f"q{i}",
            "chunk_id": f"p{i}",
            "question": f"Q{i}?",
            "passage": "P",
            "route": "drug",
            "split": "test",
        }
        for i in range(120)
    ]
    write_records(pool, run_dir / "pool.jsonl")
    write_records(
        [
            {
                "question_id": f"q{i}",
                "systems": {system: [f"p{i}"] for system in ("bm25", "dense", "hybrid")},
            }
            for i in range(120)
        ],
        run_dir / "rankings.jsonl",
    )
    first = tmp_path / "r1.jsonl"
    second = tmp_path / "r2.jsonl"
    write_records([{"case_id": f"c{i}", "relevance": 1} for i in range(120)], first)
    write_records(
        [{"case_id": f"c{i}", "relevance": 0 if i == 0 else 1} for i in range(120)], second
    )
    output = tmp_path / "scored"
    run(
        Namespace(
            run=run_dir,
            reviewer_1=first,
            reviewer_2=second,
            adjudication=None,
            output=output,
            seed=573,
            bootstrap_samples=0,
        )
    )
    assert len(read_records(output / "adjudication.template.jsonl")) == 1
    assert not (output / "consensus.jsonl").exists()
    assert '"status": "needs_adjudication"' in (output / "report.json").read_text()

    adjudication = tmp_path / "adjudication.jsonl"
    write_records([{"case_id": "c0", "relevance": 1}], adjudication)
    scored = tmp_path / "adjudicated"
    run(
        Namespace(
            run=run_dir,
            reviewer_1=first,
            reviewer_2=second,
            adjudication=adjudication,
            output=scored,
            seed=573,
            bootstrap_samples=0,
        )
    )
    assert len(read_records(scored / "consensus.jsonl")) == 120
    assert '"status": "scored"' in (scored / "report.json").read_text()


def test_proxy_route_groups_use_frozen_route_and_split():
    questions = [
        {"id": "a", "split": "dev", "route": "drug"},
        {"id": "b", "split": "test", "route": "lab"},
    ]
    report = {
        "per_question": [
            {
                "question_id": "a",
                "system": "bm25",
                "metrics": {"precision@1": 1, "recall@5": 1, "reciprocal_rank_observed": 1},
            },
            {
                "question_id": "b",
                "system": "bm25",
                "metrics": {"precision@1": 0, "recall@5": 0, "reciprocal_rank_observed": 0},
            },
        ]
    }
    # The helper requires a complete grid of all three systems.
    report["per_question"] += [
        {**row, "system": system}
        for system in ("dense", "hybrid")
        for row in list(report["per_question"])
    ]
    groups = proxy_route_groups(report, questions)
    assert (
        next(row for row in groups if row["route"] == "drug" and row["system"] == "bm25")[
            "metrics"
        ]["precision@1"]
        == 1
    )
    assert (
        next(row for row in groups if row["route"] == "lab" and row["system"] == "bm25")["metrics"][
            "precision@1"
        ]
        == 0
    )
