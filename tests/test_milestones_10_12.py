import pytest

from trustmed.evaluation.benchmark_agent import EvaluationAgent, check_leakage, run_system
from trustmed.evaluation.dev_bridge import convert_dev_questions
from trustmed.evaluation.section_metrics import section_scores
from trustmed.preprocessing.chunking import chunk_document
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.hybrid import HybridRetriever


def test_failure_views_and_leakage():
    qs = [
        {
            "id": str(i),
            "question": f"Example question {i}?",
            "dataset": "synthetic",
            "split": "test",
            "source": "fixture",
            "relevant_document_ids": ["d"],
        }
        for i in range(2)
    ]
    predictions = [
        {"system": "s", "question_id": "0", "retrieved_document_ids": ["d"]},
        {"system": "s", "question_id": "1", "error": "TimeoutError"},
    ]
    v = EvaluationAgent().evaluate(qs, predictions)["groups"][0]["retrieval_views"]
    assert v["coverage"] == v["failure_rate"] == 0.5
    assert v["success_only"]["precision@1"] == 1
    assert v["all_queries"]["precision@1"] == 0.5
    assert check_leakage(qs, [{"text": "Different ordinary words"}])["status"] == "PASS"
    corpus = [{"text": "Example question 0? Explanation follows."}]
    assert check_leakage(qs, corpus)["status"] == "REVIEW"
    seen = []
    run_system(qs, lambda request: seen.append(request) or {}, "s", {}, corpus)
    assert all(set(x) == {"question", "options"} for x in seen)
    with pytest.raises(ValueError, match="FAIL"):
        run_system(qs, lambda request: {}, "s", {}, [{"metadata": {"answer_key": True}}])


def test_bridge_and_sections(make_document):
    doc = make_document("A passage", "Title")
    qs = [{"id": "q", "question": "Question?", "relevant_document_titles": ["Title"]}]
    assert convert_dev_questions(qs, [doc])[0]["relevant_document_ids"] == [doc.document_id]
    assert convert_dev_questions(qs, [doc])[0]["id"] == "q"
    with pytest.raises(ValueError):
        convert_dev_questions(qs, [])
    with pytest.raises(ValueError):
        convert_dev_questions(qs, [doc, doc])
    with pytest.raises(ValueError):
        convert_dev_questions(qs, [doc, doc.model_copy(update={"document_id": "other"})])
    chunks = chunk_document(doc)
    hits = BM25Retriever(chunks).search("passage")
    judgment = {"relevant_sections": [{"document_title": "Title", "section_title": "Symptoms"}]}
    assert section_scores(hits, judgment)["reciprocal_rank_observed"] == 0
    hits[0].metadata["section_title"] = "Symptoms"
    assert section_scores(hits, judgment)["reciprocal_rank_observed"] == 1
    wrong = hits[0].model_copy(deep=True)
    wrong.metadata["section_title"] = "Other section"
    assert section_scores([wrong, hits[0]], judgment)["reciprocal_rank_observed"] == 0.5
    judgment["relevant_sections"].append({"document_title": "Title", "section_title": "Tests"})
    assert section_scores(hits, judgment)["recall@1"] == 0.5
    assert section_scores(hits, {"relevant_sections": []}) is None


def test_rrf_candidates_ties_and_provenance(make_document):
    chunks = [chunk_document(make_document(f"Passage {i}", str(i), str(i)))[0] for i in range(3)]
    base = BM25Retriever(chunks)
    all_hits = base.search("Passage", top_k=3)

    class Fake:
        def __init__(self, hits):
            self.chunks = chunks
            self.hits = hits

        def search(self, query, top_k):
            return self.hits[:top_k]

    hybrid = HybridRetriever(Fake(all_hits[:2]), Fake([all_hits[0], all_hits[2]]))
    hits = hybrid.search("Passage", top_k=3)
    assert hits[0].score == pytest.approx(2 / 61)
    assert len(hits) == 3
    assert hits[0].evidence == all_hits[0].evidence
    assert {h.metadata["bm25_rank"] for h in hits} == {1, 2, None}
    assert hits == hybrid.search("Passage", top_k=3)
    assert len(hybrid.search("Passage", top_k=1)) == 1
    with pytest.raises(ValueError):
        hybrid.search("q", top_k=0)


def test_answer_key_text_fails():
    with pytest.raises(ValueError, match="FAIL"):
        check_leakage([], [{"raw_text": "Answer key: question 1 yes"}])
