import json
from pathlib import Path

import pytest

from trustmed.evaluation.releases import (
    freeze_release,
    inspect_release,
    select_for_scoring,
    verify_release,
)


def prepare(root, *, test_question="Test fixture?", review="pending"):
    root.mkdir()
    for split in ("dev", "validation", "test"):
        q = dict(
            id=split,
            question=test_question if split == "test" else f"{split} fixture?",
            dataset="curated",
            split=split,
            source="fixture",
            domain="lab",
            review_status=review,
            judgment_version="1",
            relevant_document_ids=["doc"] if review == "reviewed" else [],
        )
        (root / f"{split}.jsonl").write_text(json.dumps(q) + "\n", encoding="utf-8")


def test_freeze_and_mutation(tmp_path):
    root = tmp_path / "v1"
    prepare(root)
    manifest = freeze_release(root, "v1")
    actual, rows = verify_release(root)
    assert actual == manifest == inspect_release(root, "v1")[0]
    assert [q.split for q in rows] == ["dev", "validation", "test"]
    with pytest.raises(ValueError, match="reviewed"):
        select_for_scoring(rows, "test")
    path = root / "test.jsonl"
    path.write_bytes(path.read_bytes() + b"\n")
    assert inspect_release(root, "v1")[0]["sha256"] != manifest["sha256"]
    with pytest.raises(ValueError, match="changed"):
        verify_release(root)


def test_review_revision_preserves_questions(tmp_path):
    v1, v2, v3 = (tmp_path / f"v{i}" for i in (1, 2, 3))
    prepare(v1)
    freeze_release(v1, "v1")
    prepare(v2, review="reviewed")
    freeze_release(v2, "v2", review_of=v1)
    assert select_for_scoring(verify_release(v2)[1], "test")[0].review_status == "reviewed"
    prepare(v3, test_question="Edited question?", review="reviewed")
    with pytest.raises(ValueError, match="wording"):
        freeze_release(v3, "v3", review_of=v1)


def test_checked_in_release():
    root = Path(__file__).parents[1] / "data/eval/releases/v1"
    manifest, rows = verify_release(root)
    assert manifest["question_count"] == 19
    assert len(select_for_scoring(rows, "dev")) == 13
