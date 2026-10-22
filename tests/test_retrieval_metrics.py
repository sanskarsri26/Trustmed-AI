import pytest

from trustmed.evaluation.retrieval_metrics import (
    RetrievalQuestion,
    evaluate,
    precision_at_k,
    ranked_document_titles,
    recall_at_k,
    reciprocal_rank,
)
from trustmed.preprocessing.chunking import chunk_document
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.schemas import EvidenceItem, RetrievalResult


def results(titles):
    from datetime import datetime, timezone

    return [
        RetrievalResult(
            query="q",
            chunk_id=f"c{i}",
            rank=i + 1,
            score=1.0,
            retriever="bm25",
            evidence=EvidenceItem(
                evidence_id=f"e{i}",
                document_id=title,
                source_name="source",
                source_type="authoritative_medical",
                passage_text="text",
                title=title,
                retrieved_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
            ),
        )
        for i, title in enumerate(titles)
    ]


def test_exact_metrics_and_duplicate_document_handling():
    hits = results(["Wrong", "A", "A", "B"])
    assert ranked_document_titles(hits) == ["wrong", "a", "b"]
    assert precision_at_k(hits, ["A", "B"], 1) == 0
    assert precision_at_k(hits, ["A", "B"], 3) == pytest.approx(2 / 3)
    assert recall_at_k(hits, ["A", "B"], 2) == 0.5
    assert recall_at_k(hits, ["A", "B"], 3) == 1
    assert reciprocal_rank(hits, ["A", "B"]) == 0.5
    assert precision_at_k(hits, ["A", "B"], 5) == 0.4
    assert recall_at_k(hits, ["A"], 5) == 1
    assert reciprocal_rank(hits, ["Missing"]) == 0
    assert precision_at_k([], ["A"], 3) == 0
    assert recall_at_k([], ["A"], 3) == 0
    assert reciprocal_rank([], ["A"]) == 0
    assert reciprocal_rank(results(["  A1C  "]), ["a1c"]) == 1
    with pytest.raises(ValueError):
        precision_at_k(hits, ["A"], 0)
    with pytest.raises(ValueError):
        recall_at_k(hits, [], 1)


def test_macro_evaluation_and_validation(make_document):
    chunks = [
        chunk_document(make_document("alpha", "A", "a"))[0],
        chunk_document(make_document("beta", "B", "b"))[0],
    ]
    retriever = BM25Retriever(chunks)
    questions = [
        RetrievalQuestion(
            id="1", question="alpha", relevant_document_titles=["A"], domain="clinical"
        ),
        RetrievalQuestion(
            id="2", question="unmatched", relevant_document_titles=["B"], domain="lab"
        ),
    ]
    assert evaluate(retriever, questions, [1, 3]) == {
        "Precision@1": 0.5,
        "Precision@3": pytest.approx(1 / 6),
        "Recall@1": 0.5,
        "Recall@3": 0.5,
        "MRR": 0.5,
    }
    with pytest.raises(ValueError, match="empty"):
        evaluate(retriever, [], [1])
    with pytest.raises(ValueError, match="Duplicate"):
        evaluate(retriever, [questions[0], questions[0]], [1])
    questions[0].relevant_document_titles = ["Missing"]
    with pytest.raises(ValueError, match="missing from corpus"):
        evaluate(retriever, questions, [1])
