"""Compare independent retrievers with identical chunks and fixed title judgments."""

from collections import Counter
from dataclasses import dataclass

from trustmed.evaluation.retrieval_metrics import (
    RetrievalQuestion,
    evaluate,
    normalize_title,
    ranked_document_titles,
)
from trustmed.schemas import Chunk, RetrievalResult


def first_relevant_rank(results: list[RetrievalResult], expected_titles: list[str]) -> int | None:
    expected = {normalize_title(title) for title in expected_titles}
    for rank, title in enumerate(ranked_document_titles(results), 1):
        if title in expected:
            return rank
    return None


def winner(bm25_rank: int | None, dense_rank: int | None) -> str:
    if bm25_rank is None and dense_rank is None:
        return "Neither"
    if bm25_rank is None:
        return "Dense"
    if dense_rank is None:
        return "BM25"
    if bm25_rank == dense_rank:
        return "Tie"
    return "BM25" if bm25_rank < dense_rank else "Dense"


def preview(results: list[RetrievalResult], k: int = 3) -> list[dict]:
    """Chunk-level previews; these are not the deduplicated metric rankings."""
    return [
        {
            "chunk_id": result.chunk_id,
            "score": result.score,
            "title": result.evidence.title if result.evidence else None,
            "section": result.metadata.get("section_title"),
            "url": result.evidence.url if result.evidence else None,
            "text_preview": result.evidence.passage_text[:240] if result.evidence else None,
        }
        for result in results[:k]
    ]


@dataclass
class _Rankings:
    chunks: list[Chunk]
    by_query: dict[str, list[RetrievalResult]]

    def search(self, query: str, top_k: int) -> list[RetrievalResult]:
        return self.by_query[query][:top_k]


def compare_retrievers(bm25, dense, questions: list[RetrievalQuestion], ks: list[int]) -> dict:
    left = {c.chunk_id: c.model_dump_json() for c in bm25.chunks}
    right = {c.chunk_id: c.model_dump_json() for c in dense.chunks}
    if left != right:
        raise ValueError("Both retrievers must use the exact same chunk corpus")
    # Compute each question once per retriever, then reuse the unchanged metric harness.
    rankings = []
    for retriever in (bm25, dense):
        by_query = {
            q.question: retriever.search(q.question, top_k=max(1, len(retriever.chunks)))
            for q in questions
        }
        rankings.append(_Rankings(retriever.chunks, by_query))
    bm25_metrics = evaluate(rankings[0], questions, ks)
    dense_metrics = evaluate(rankings[1], questions, ks)
    diagnostics = []
    for question in questions:
        b = rankings[0].by_query[question.question]
        d = rankings[1].by_query[question.question]
        b_rank = first_relevant_rank(b, question.relevant_document_titles)
        d_rank = first_relevant_rank(d, question.relevant_document_titles)
        diagnostics.append(
            {
                "id": question.id,
                "question": question.question,
                "expected_titles": question.relevant_document_titles.copy(),
                "bm25_first_relevant_rank": b_rank,
                "dense_first_relevant_rank": d_rank,
                "bm25_top_result": b[0].evidence.title if b and b[0].evidence else None,
                "dense_top_result": d[0].evidence.title if d and d[0].evidence else None,
                "bm25_top3": preview(b),
                "dense_top3": preview(d),
                "winner": winner(b_rank, d_rank),
            }
        )
    counts = Counter(row["winner"] for row in diagnostics)
    return {
        "bm25": bm25_metrics,
        "dense": dense_metrics,
        "questions": len(questions),
        "ks": ks,
        "per_query": diagnostics,
        "winner_counts": {key: counts[key] for key in ("BM25", "Dense", "Tie", "Neither")},
    }
