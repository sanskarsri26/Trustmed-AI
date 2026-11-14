"""Convert existing title judgments without duplicating the development questions."""

from trustmed.evaluation.benchmark_agent import validate_questions
from trustmed.evaluation.retrieval_metrics import normalize_title


def convert_dev_questions(questions, documents):
    questions = list(questions)
    titles = {}
    judged = {
        normalize_title(title)
        for q in questions
        for title in (q.model_dump() if hasattr(q, "model_dump") else q)["relevant_document_titles"]
    }
    ids = set()
    for document in documents:
        key = document.document_id
        if key in ids:
            raise ValueError("Duplicate document ID: " + key)
        ids.add(key)
        if not document.title:
            raise ValueError("Missing document title: " + key)
        title = normalize_title(document.title)
        if title in titles and title in judged:
            raise ValueError("Ambiguous document title: " + document.title)
        titles[title] = key
    converted = []
    for q in questions:
        record = q.model_dump() if hasattr(q, "model_dump") else q
        relevant = []
        for title in record["relevant_document_titles"]:
            normalized = normalize_title(title)
            if normalized not in titles:
                raise ValueError("Unknown relevant document title: " + title)
            relevant.append(titles[normalized])
        converted.append(
            {
                "id": record["id"],
                "question": record["question"],
                "dataset": "curated",
                "split": "dev",
                "source": "data/eval/dev_retrieval_questions.jsonl",
                "relevant_document_ids": relevant,
            }
        )
    validate_questions(converted)
    return converted
