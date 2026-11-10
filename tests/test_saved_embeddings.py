import json

import pytest

from trustmed.retrieval.batch_embeddings import chunks_from, file_hash, write_embeddings
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.config import DenseConfig
from trustmed.retrieval.dense import DenseRetriever
from trustmed.retrieval.hybrid import HybridRetriever


class FakeEncoder:
    def __init__(self):
        self.document_calls = 0
        self.info = {"model_name": "mock", "resolved_revision": "fixed"}

    def encode_document(self, texts, **kwargs):
        self.document_calls += 1
        return [[1, 0] if "kidney" in t else [0, 1] for t in texts]

    def encode_query(self, texts, **kwargs):
        return [[1, 0] for _ in texts]


@pytest.fixture
def artifacts(tmp_path):
    path = tmp_path / "chunks.jsonl"
    rows = [
        dict(
            chunk_id=f"c{i}",
            document_id=f"d{i}",
            text=text,
            source_name="MedlinePlus",
            source_type="authoritative_medical",
            title=f"Title {i}",
            url="https://medlineplus.gov/diabetes.html",
            chunk_index=0,
            retrieved_at="2026-11-09T00:00:00Z",
        )
        for i, text in enumerate(["kidney tests", "blood glucose", "diabetes symptoms"])
    ]
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    output = tmp_path / "artifact"
    write_embeddings(path, output, FakeEncoder().encode_document, model="mock", revision="fixed")
    return path, output, DenseConfig(model_name="mock", revision="fixed")


def test_saved_dense_and_hybrid_match_without_reencoding(artifacts):
    path, output, config = artifacts
    encoder = FakeEncoder()
    saved = DenseRetriever.from_artifacts(path, output, config, encoder=encoder)
    saved.build_index()
    fresh = DenseRetriever(list(chunks_from(path)), config, encoder=FakeEncoder())
    bm25 = BM25Retriever(saved.chunks)
    for a, b in [(saved, fresh), (HybridRetriever(bm25, saved), HybridRetriever(bm25, fresh))]:
        got = a.search("kidney", top_k=3)
        expected = b.search("kidney", top_k=3)
        assert [r.chunk_id for r in got] == [r.chunk_id for r in expected]
        assert [r.score for r in got] == pytest.approx([r.score for r in expected])
        assert got[0].evidence.document_id == "d0"
        assert got[0].evidence.url == "https://medlineplus.gov/diabetes.html"
    assert encoder.document_calls == 0
    assert saved.search("kidney")[0].metadata["index_source"] == "saved"


@pytest.mark.parametrize(
    "field,value",
    [
        ("revision", "different"),
        ("model_name", "another"),
        ("normalize_embeddings", False),
    ],
)
def test_incompatible_encoder_rejected(artifacts, field, value):
    path, output, config = artifacts
    with pytest.raises(ValueError, match="configuration"):
        DenseRetriever.from_artifacts(path, output, config.model_copy(update={field: value}))


def test_changed_input_bytes_rejected(artifacts):
    path, output, config = artifacts
    with path.open("ab") as handle:
        handle.write(b"\n")
    with pytest.raises(ValueError, match="chunk-file SHA-256"):
        DenseRetriever.from_artifacts(path, output, config)


def test_rehashed_metadata_still_must_align(artifacts):
    path, output, config = artifacts
    metadata = output / "metadata.jsonl"
    rows = [json.loads(line) for line in metadata.read_text(encoding="utf-8").splitlines()]
    rows[0]["document_id"] = "wrong"
    metadata.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    manifest = output / "manifest.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["files"]["metadata.jsonl"] = file_hash(metadata)
    manifest.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="chunk/document ID"):
        DenseRetriever.from_artifacts(path, output, config)


def test_resolved_query_revision_must_match(artifacts):
    path, output, config = artifacts
    encoder = FakeEncoder()
    encoder.info["resolved_revision"] = "different"
    retriever = DenseRetriever.from_artifacts(path, output, config, encoder=encoder)
    with pytest.raises(ValueError, match="Query encoder revision"):
        retriever.search("kidney")
