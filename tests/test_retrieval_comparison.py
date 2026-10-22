from copy import deepcopy

import pytest

from trustmed.evaluation.retrieval_comparison import compare_retrievers, first_relevant_rank, winner
from trustmed.evaluation.retrieval_metrics import RetrievalQuestion
from trustmed.preprocessing.chunking import chunk_document
from trustmed.schemas import EvidenceItem, RetrievalResult


@pytest.mark.parametrize(
    "bm25,dense,expected",
    [
        (1, 2, "BM25"),
        (3, 1, "Dense"),
        (2, 2, "Tie"),
        (None, None, "Neither"),
        (None, 4, "Dense"),
        (4, None, "BM25"),
    ],
)
def test_winner_logic(bm25, dense, expected):
    assert winner(bm25, dense) == expected


def test_comparison_exact_metrics_ranks_and_identical_judgments(make_document):
    chunks = [chunk_document(make_document(title, title, title))[0] for title in ["A", "B", "C"]]

    def hits(titles):
        results = []
        for rank, title in enumerate(titles, 1):
            chunk = next(c for c in chunks if c.title == title)
            evidence = EvidenceItem(
                evidence_id=f"e{rank}",
                document_id=chunk.document_id,
                source_name=chunk.source_name,
                source_type=chunk.source_type,
                title=title,
                passage_text=title,
                retrieved_at=chunk.retrieved_at,
            )
            results.append(
                RetrievalResult(
                    query="q",
                    chunk_id=chunk.chunk_id,
                    rank=rank,
                    score=1.0,
                    retriever="fake",
                    evidence=evidence,
                )
            )
        return results

    class FakeRetriever:
        def __init__(self, rankings):
            self.chunks = chunks
            self.rankings = rankings
            self.calls = []

        def search(self, query, top_k):
            self.calls.append((query, top_k))
            return hits(self.rankings[query])[:top_k]

    b = FakeRetriever({"q1": ["A", "B"], "q2": ["B", "C", "A"], "q3": ["B", "A"], "q4": ["B"]})
    d = FakeRetriever({"q1": ["B", "A"], "q2": ["A", "B"], "q3": ["B", "A"], "q4": ["C"]})
    questions = [
        RetrievalQuestion(id=q, question=q, relevant_document_titles=["A"], domain="lab")
        for q in ["q1", "q2", "q3", "q4"]
    ]
    before = deepcopy(questions)
    report = compare_retrievers(b, d, questions, [1, 3, 5])
    assert questions == before
    assert b.calls == d.calls == [(q.question, 3) for q in questions]
    assert report["winner_counts"] == {"BM25": 1, "Dense": 1, "Tie": 1, "Neither": 1}
    assert report["bm25"]["Precision@1"] == report["dense"]["Precision@1"] == 0.25
    assert report["bm25"]["Recall@3"] == report["dense"]["Recall@3"] == 0.75
    assert report["bm25"]["MRR"] == pytest.approx((1 + 1 / 3 + 1 / 2) / 4)
    assert report["dense"]["MRR"] == 0.5
    assert report["per_query"][1]["bm25_first_relevant_rank"] == 3
    assert report["per_query"][1]["dense_top_result"] == "A"
    assert first_relevant_rank(hits(["B", "B", "A"]), [" a "]) == 2
    assert first_relevant_rank([], ["A"]) is None
    d.chunks = chunks[:1]
    with pytest.raises(ValueError, match="exact same"):
        compare_retrievers(b, d, questions, [1])
