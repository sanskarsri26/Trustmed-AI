"""Validation and byte-level fingerprints for versioned evaluation releases."""

import hashlib
import json
import re
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from trustmed.schemas.common import Identifier

SPLITS = ("dev", "validation", "test")


class SectionJudgment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    document_id: Identifier
    section_title: Identifier
    grade: int | None = Field(default=None, ge=1, strict=True)


class ReleaseQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: Identifier
    question: Identifier
    dataset: Identifier
    split: Literal["dev", "validation", "test"]
    source: Identifier
    domain: Literal["clinical", "drug", "lab", "mixed"]
    relevant_document_ids: list[Identifier] = Field(default_factory=list)
    relevance_grades: dict[Identifier, Annotated[int, Field(strict=True, ge=1)]] | None = None
    relevant_sections: list[SectionJudgment] = Field(default_factory=list)
    review_status: Literal["pending", "reviewed", "disputed"]
    judgment_version: Identifier

    @model_validator(mode="after")
    def check_judgments(self):
        ids = set(self.relevant_document_ids)
        if len(ids) != len(self.relevant_document_ids):
            raise ValueError("Duplicate document judgments")
        if self.review_status == "reviewed" and not ids:
            raise ValueError("Reviewed retrieval questions need document judgments")
        if self.relevance_grades is not None and (
            set(self.relevance_grades) != ids
            or not ids
            or any(type(g) is not int or g < 1 for g in self.relevance_grades.values())
        ):
            raise ValueError("Positive integer grades must cover exactly the relevant documents")
        graded = [s.grade is not None for s in self.relevant_sections]
        if any(graded) and not all(graded):
            raise ValueError("Section grades must cover every relevant section or none")
        sections = {(s.document_id, s.section_title.casefold()) for s in self.relevant_sections}
        if len(sections) != len(self.relevant_sections) or any(d not in ids for d, _ in sections):
            raise ValueError("Duplicate section or section outside document judgments")
        return self

    def benchmark_record(self):
        record = {
            "id": self.id,
            "question": self.question,
            "dataset": self.dataset,
            "split": self.split,
            "source": self.source,
            "relevant_document_ids": self.relevant_document_ids or None,
        }
        if self.relevance_grades is not None:
            record["relevance_grades"] = self.relevance_grades
        return record


def inspect_release(root, version):
    if not re.fullmatch(r"v[1-9][0-9]*", version):
        raise ValueError("Use a version such as v1")
    root = Path(root)
    rows, files, seen_ids, seen_text = [], {}, set(), set()
    for split in SPLITS:
        name = f"{split}.jsonl"
        payload = (root / name).read_bytes()
        records = []
        for line in payload.decode("utf-8").splitlines():
            if not line.strip():
                continue
            q = ReleaseQuestion.model_validate_json(line)
            normalized = " ".join(re.findall(r"\w+", q.question.casefold()))
            if q.split != split or q.id in seen_ids or normalized in seen_text:
                raise ValueError(f"Wrong split or duplicate question: {q.id}")
            seen_ids.add(q.id)
            seen_text.add(normalized)
            records.append(q)
        files[name] = {
            "sha256": hashlib.sha256(payload).hexdigest(),
            "questions": len(records),
            "document_judgments": sum(len(q.relevant_document_ids) for q in records),
            "section_judgments": sum(len(q.relevant_sections) for q in records),
            "review_status": {
                s: sum(q.review_status == s for q in records)
                for s in ("pending", "reviewed", "disputed")
            },
        }
        rows.extend(records)
    manifest = {"eval_version": version, "question_count": len(rows), "files": files}
    review = root / "review.json"
    if review.exists():
        manifest["review_sha256"] = hashlib.sha256(review.read_bytes()).hexdigest()
    canonical = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    manifest["sha256"] = hashlib.sha256(canonical).hexdigest()
    return manifest, rows


def freeze_release(root, version, *, review_of=None):
    manifest, rows = inspect_release(root, version)
    if review_of is not None:
        previous, old_rows = verify_release(review_of)
        if previous["eval_version"] == version:
            raise ValueError("A review release must use a new version")
        fields = ("id", "question", "dataset", "split", "source", "domain")

        def identity(q):
            return tuple(getattr(q, name) for name in fields)

        if sorted(map(identity, rows)) != sorted(map(identity, old_rows)):
            raise ValueError("Review releases cannot change question identity, wording, or split")
    with (Path(root) / "manifest.json").open("x", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2)
        handle.write("\n")
    return manifest


def verify_release(root):
    expected = json.loads((Path(root) / "manifest.json").read_text(encoding="utf-8"))
    actual, rows = inspect_release(root, expected["eval_version"])
    if actual != expected:
        raise ValueError("Frozen evaluation release changed; create a new version")
    return actual, rows


def select_for_scoring(rows, split):
    selected = [q for q in rows if q.split == split]
    if not selected:
        raise ValueError("Selected split is empty")
    if split != "dev" and any(q.review_status != "reviewed" for q in selected):
        raise ValueError("Validation/test scoring requires independently reviewed judgments")
    return selected
