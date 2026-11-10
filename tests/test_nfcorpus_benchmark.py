"""Dataset conversion guards for the external held-out retrieval protocol."""

import hashlib
import json
from zipfile import ZipFile

import pytest

from scripts import prepare_nfcorpus
from trustmed.evaluation.benchmark_agent import read_records
from trustmed.jsonl import read_jsonl
from trustmed.schemas import Document


def test_prepare_nfcorpus_keeps_test_qrels_separate(tmp_path, monkeypatch):
    archive = tmp_path / "nfcorpus.zip"
    with ZipFile(archive, "w") as output:
        output.writestr(
            "nfcorpus/corpus.jsonl",
            json.dumps(
                {
                    "_id": "MED-1",
                    "title": "Medical article",
                    "text": "Evidence text",
                    "metadata": {},
                }
            )
            + "\n",
        )
        output.writestr(
            "nfcorpus/queries.jsonl",
            json.dumps({"_id": "PLAIN-1", "text": "What is the evidence?"}) + "\n",
        )
        output.writestr(
            "nfcorpus/qrels/test.tsv", "query-id\tcorpus-id\tscore\nPLAIN-1\tMED-1\t2\n"
        )
    monkeypatch.setattr(
        prepare_nfcorpus, "EXPECTED_MD5", hashlib.md5(archive.read_bytes()).hexdigest()
    )
    target = tmp_path / "prepared"
    prepare_nfcorpus.convert(archive, target, "configs/retrieval.yaml", "test")
    question = read_records(target / "questions.jsonl")[0]
    document = next(read_jsonl(target / "documents.jsonl", Document))
    assert question["relevance_grades"] == {"MED-1": 2}
    assert "What is the evidence?" not in document.raw_text
    assert "relevance_grades" not in document.metadata
    assert json.loads((target / "manifest.json").read_text())["questions"] == 1
    with pytest.raises(ValueError, match="already exists"):
        prepare_nfcorpus.convert(archive, target, "configs/retrieval.yaml", "test")


def test_prepare_nfcorpus_rejects_wrong_archive_checksum(tmp_path):
    archive = tmp_path / "nfcorpus.zip"
    archive.write_bytes(b"not the pinned release")
    with pytest.raises(ValueError, match="MD5 differs"):
        prepare_nfcorpus.convert(archive, tmp_path / "out", "configs/retrieval.yaml", "test")
