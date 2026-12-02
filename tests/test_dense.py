import subprocess
import sys

import numpy as np
import pytest

from trustmed.preprocessing.chunking import chunk_document
from trustmed.retrieval.config import DenseConfig
from trustmed.retrieval.dense import DenseRetriever, share_query_encoding
from trustmed.schemas import RetrievalResult


class FakeEncoder:
    info = {"model_name": "offline-fixed-vectors"}

    def __init__(self, documents=None, query=None):
        self.documents = documents if documents is not None else [[10, 0], [0.8, 0.6], [0, 2]]
        self.query = query if query is not None else [[1, 0]]
        self.calls = []

    def encode_document(self, texts, **kwargs):
        self.calls.append(("document", texts, kwargs))
        return np.asarray(self.documents)

    def encode_query(self, texts, **kwargs):
        self.calls.append(("query", texts, kwargs))
        return np.asarray(self.query)


@pytest.fixture
def chunks(make_document):
    return [
        chunk_document(make_document(f"Passage {i} with A1C 6.5%.", f"Title {i}", f"d{i}"))[0]
        for i in range(3)
    ]


def test_cosine_ranking_api_result_fields_and_provenance(chunks):
    fake = FakeEncoder()
    retriever = DenseRetriever(
        chunks, DenseConfig(normalize_embeddings=False, batch_size=2), encoder=fake
    )
    retriever.build_index()
    hits = retriever.search("Question", top_k=2)
    assert [h.chunk_id for h in hits] == [chunks[0].chunk_id, chunks[1].chunk_id]
    assert [h.score for h in hits] == pytest.approx([1.0, 0.8])
    assert len(fake.calls[0][1]) == len(chunks)
    assert fake.calls[0][1] == [c.text for c in chunks]
    assert fake.calls[0][0] == "document" and fake.calls[1][0] == "query"
    assert fake.calls[1][1] == ["Question"]
    assert fake.calls[0][2]["batch_size"] == 2
    assert fake.calls[0][2]["normalize_embeddings"] is False
    for index, hit in enumerate(hits):
        assert hit.rank == index + 1 and hit.query == "Question" and hit.retriever == "dense"
        assert RetrievalResult.model_validate_json(hit.model_dump_json()) == hit
        source = chunks[index]
        assert hit.evidence.passage_text == source.text
        assert hit.evidence.metadata == source.metadata
        for field in [
            "document_id",
            "chunk_id",
            "source_name",
            "source_type",
            "title",
            "url",
            "published_at",
            "retrieved_at",
            "evidence_kind",
        ]:
            assert getattr(hit.evidence, field) == getattr(source, field)
    assert hits == retriever.search("Question", top_k=2)
    assert len(retriever.search("Question", top_k=100)) == 3


def test_turn_shares_only_identical_encoding_and_ranks_each_matrix(chunks):
    encoder = FakeEncoder()
    clinical = DenseRetriever(chunks, encoder=encoder)
    experience = DenseRetriever(list(reversed(chunks)), encoder=encoder)
    expected = [r.chunk_id for r in experience.search("question")]
    encoder.calls.clear()
    with share_query_encoding():
        clinical_hits = clinical.search("question")
        assert [r.chunk_id for r in experience.search("question")] == expected
        assert clinical_hits[0].chunk_id != expected[0]
        experience.search("different")
        experience.config.batch_size += 1
        experience.search("different")
        different_encoder = FakeEncoder()
        experience.encoder = different_encoder
        experience.search("different")
        assert [c[0] for c in different_encoder.calls] == ["query"]
    with share_query_encoding():
        clinical.search("question")
    assert [c[1] for c in encoder.calls if c[0] == "query"] == [
        ["question"],
        ["different"],
        ["different"],
        ["question"],
    ]


def test_stable_ties_input_isolation_and_automatic_build(chunks):
    fake = FakeEncoder(documents=[[1, 0]] * 3)
    retriever = DenseRetriever(chunks, encoder=fake)
    hits = retriever.search("question")
    assert [h.chunk_id for h in hits] == sorted(c.chunk_id for c in chunks)
    chunks[0].text = "Changed outside the index"
    assert all("Changed" not in h.evidence.passage_text for h in retriever.search("question"))
    assert sum(call[0] == "document" for call in fake.calls) == 1


def test_empty_and_invalid_top_k_do_not_load_model(chunks):
    retriever = DenseRetriever([])
    retriever.build_index()
    assert retriever.encoder is None
    assert retriever.search("test") == []
    assert DenseRetriever(chunks).search("   ") == []
    with pytest.raises(ValueError, match="positive"):
        retriever.search("q", top_k=0)
    with pytest.raises(ValueError, match="Duplicate"):
        DenseRetriever([chunks[0], chunks[0]])


@pytest.mark.parametrize("vectors", [[], [[0, 0]] * 3, [[float("nan"), 1]] * 3, [[1, 0]]])
def test_invalid_document_vectors_rejected(chunks, vectors):
    with pytest.raises(ValueError):
        DenseRetriever(chunks, encoder=FakeEncoder(documents=vectors)).build_index()


def test_dimension_mismatch_and_zero_query(chunks):
    with pytest.raises(ValueError, match="dimensions differ"):
        DenseRetriever(chunks, encoder=FakeEncoder(query=[[1, 2, 3]])).search("q")
    with pytest.raises(ValueError, match="zero vector"):
        DenseRetriever(chunks, encoder=FakeEncoder(query=[[0, 0]])).search("q")


def test_empty_dense_cli_never_downloads(tmp_path):
    path = tmp_path / "empty.jsonl"
    path.write_text("")
    command = [sys.executable, "scripts/search_dense.py", "--chunks", str(path), "--query", "test"]
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "No results" in result.stdout
    result = subprocess.run(command + ["--top-k", "0"], capture_output=True, text=True)
    assert result.returncode == 2
