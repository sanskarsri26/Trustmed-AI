"""Document-level metrics for a tiny fixed development set, not a final benchmark."""

import unicodedata

from pydantic import Field

from trustmed.schemas import RetrievalResult
from trustmed.schemas.common import Contract, Identifier


class RetrievalQuestion(Contract):
    id: Identifier
    question: Identifier
    relevant_document_titles: list[Identifier] = Field(min_length=1)
    relevant_sections: list[str] = Field(default_factory=list)
    domain: str


def normalize_title(title: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", title).casefold().split())


def ranked_document_titles(results: list[RetrievalResult]) -> list[str]:
    """Collapse repeated chunks to the first occurrence of each document title.

    Development judgments identify documents by title. K counts UNIQUE documents,
    not chunks; repeated hits cannot inflate precision or consume recall slots.
    """
    titles = []
    seen = set()
    for result in results:
        if result.evidence and result.evidence.title:
            title = normalize_title(result.evidence.title)
            if title not in seen:
                seen.add(title)
                titles.append(title)
    return titles


def _expected(titles: list[str]) -> set[str]:
    expected = {normalize_title(t) for t in titles if t.strip()}
    if not expected:
        raise ValueError("At least one relevant document title is required")
    return expected


def precision_at_k(results: list[RetrievalResult], relevant_titles: list[str], k: int) -> float:
    if k < 1:
        raise ValueError("k must be positive")
    expected = _expected(relevant_titles)
    return len(set(ranked_document_titles(results)[:k]) & expected) / k


def recall_at_k(results: list[RetrievalResult], relevant_titles: list[str], k: int) -> float:
    if k < 1:
        raise ValueError("k must be positive")
    expected = _expected(relevant_titles)
    return len(set(ranked_document_titles(results)[:k]) & expected) / len(expected)


def reciprocal_rank(results: list[RetrievalResult], relevant_titles: list[str]) -> float:
    expected = _expected(relevant_titles)
    for rank, title in enumerate(ranked_document_titles(results), 1):
        if title in expected:
            return 1 / rank
    return 0.0


def evaluate(retriever, questions: list[RetrievalQuestion], ks: list[int]) -> dict[str, float]:
    if not questions:
        raise ValueError("Evaluation questions must not be empty")
    if not ks or any(k < 1 for k in ks):
        raise ValueError("Evaluation cutoffs must be positive")
    if len({q.id for q in questions}) != len(questions):
        raise ValueError("Duplicate evaluation question IDs")
    corpus_titles = {normalize_title(c.title) for c in retriever.chunks if c.title}
    expected = {t for q in questions for t in _expected(q.relevant_document_titles)}
    missing = expected - corpus_titles
    if missing:
        raise ValueError(f"Judged document titles missing from corpus: {sorted(missing)}")
    totals = {f"Precision@{k}": 0.0 for k in ks}
    totals.update({f"Recall@{k}": 0.0 for k in ks})
    totals["MRR"] = 0.0
    for question in questions:
        # Retrieve the full ranked chunk list before document-level deduplication.
        results = retriever.search(question.question, top_k=max(1, len(retriever.chunks)))
        for k in ks:
            totals[f"Precision@{k}"] += precision_at_k(
                results, question.relevant_document_titles, k
            )
            totals[f"Recall@{k}"] += recall_at_k(results, question.relevant_document_titles, k)
        totals["MRR"] += reciprocal_rank(results, question.relevant_document_titles)
    return {key: value / len(questions) for key, value in totals.items()}
