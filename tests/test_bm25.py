import math

import pytest

from trustmed.preprocessing.chunking import chunk_document
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.config import BM25Config
from trustmed.retrieval.tokenization import tokenize


@pytest.fixture
def corpus(make_document):
    entries = [
        ("Metformin", "Metformin may cause side effects including nausea."),
        ("A1C", "A1C 6.5 and 5.7 are percentage values for diabetes testing."),
        ("Kidney", "Kidney albumin urine tests monitor diabetes. Blood pressure is 130/80."),
    ]
    return [chunk_document(make_document(text, title, title))[0] for title, text in entries]


@pytest.mark.parametrize(
    "query,title",
    [
        ("metformin side effects", "Metformin"),
        ("A1C 6.5 diabetes", "A1C"),
        ("kidney albumin urine diabetes", "Kidney"),
        ("130/80", "Kidney"),
    ],
)
def test_keywords_numerics_and_result_provenance(corpus, query, title):
    retriever = BM25Retriever(corpus)
    results = retriever.search(query)
    first = results[0]
    assert first.evidence.title == title
    assert first.query == query and first.rank == 1 and first.retriever == "bm25"
    assert first.score > 0
    source = next(c for c in corpus if c.chunk_id == first.chunk_id)
    assert first.evidence.passage_text == source.text
    for key in ["source_name", "source_type", "url", "published_at", "retrieved_at", "document_id"]:
        assert getattr(first.evidence, key) == getattr(source, key)
    assert first.evidence.chunk_id == first.chunk_id
    assert results == retriever.search(query)


def test_top_k_no_match_empty_and_input_isolation(corpus):
    retriever = BM25Retriever(corpus)
    assert len(retriever.search("diabetes", top_k=1)) == 1
    assert len(retriever.search("diabetes", top_k=10)) == 2
    assert retriever.search("unmatchableterm") == []
    assert retriever.search("") == []
    assert BM25Retriever([]).search("test") == []
    assert BM25Retriever([corpus[0].model_copy(update={"text": "!!!"})]).search("test") == []
    with pytest.raises(ValueError):
        retriever.search("diabetes", top_k=0)
    with pytest.raises(ValueError):
        BM25Retriever([corpus[0], corpus[0]])
    corpus[0].text = "Changed after construction"
    assert retriever.search("metformin")[0].evidence.passage_text.startswith("Metformin")


def test_tokenization():
    assert tokenize("A1C: 6.5%, 5.7; BP 130/80; vitamin B12.") == [
        "a1c",
        "6.5",
        "5.7",
        "bp",
        "130/80",
        "vitamin",
        "b12",
    ]
    assert tokenize("Ａ１Ｃ") == ["a1c"]
    assert tokenize("The A1C", lowercase=False, remove_stopwords=True) == ["A1C"]


def test_bm25_formula_and_stable_ties(make_document):
    chunks = [
        chunk_document(make_document("alpha beta", "A", "a"))[0],
        chunk_document(make_document("beta gamma", "B", "b"))[0],
    ]
    retriever = BM25Retriever(chunks, BM25Config(k1=1.5, b=0.75))
    assert retriever.search("alpha")[0].score == pytest.approx(math.log(2))
    result = retriever.search("beta")
    assert [r.chunk_id for r in result] == sorted(c.chunk_id for c in chunks)
    assert retriever.search("beta beta") == [
        r.model_copy(update={"query": "beta beta"}) for r in result
    ]
