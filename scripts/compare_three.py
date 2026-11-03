"""Frozen document and section evaluation with the shared benchmark adapter."""

import json
from pathlib import Path
from statistics import mean

from trustmed.evaluation.benchmark_agent import (
    EvaluationAgent,
    read_records,
    retrieval_adapter,
    run_system,
)
from trustmed.evaluation.dev_bridge import convert_dev_questions
from trustmed.evaluation.retrieval_comparison import preview
from trustmed.evaluation.section_metrics import section_scores
from trustmed.jsonl import read_jsonl
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.config import load_retrieval_config
from trustmed.retrieval.dense import DenseRetriever
from trustmed.retrieval.hybrid import HybridRetriever
from trustmed.schemas import Chunk, Document


def main():
    config = load_retrieval_config("configs/retrieval.yaml")
    corpus = list(read_jsonl("data/cleaned/medlineplus_documents.jsonl", Document))
    chunks = list(read_jsonl("data/chunks/medlineplus_chunks.jsonl", Chunk))
    original = read_records("data/eval/dev_retrieval_questions.jsonl")
    questions = convert_dev_questions(original, corpus)
    judgments = read_records("data/eval/dev_retrieval_judgments_v2.jsonl")
    assert [(q["id"], q["question"], q["relevant_documents"]) for q in judgments] == [
        (q["id"], q["question"], q["relevant_document_titles"]) for q in original
    ]
    bm25 = BM25Retriever(chunks, config.bm25)
    dense = DenseRetriever(chunks, config.dense)
    dense.build_index()
    systems = {
        "bm25": bm25,
        "dense": dense,
        "hybrid": HybridRetriever(bm25, dense, **config.hybrid.model_dump()),
    }
    manual = [
        "What does an A1C test measure?",
        "What kidney tests are used for people with diabetes?",
        "What are side effects of metformin?",
        "What are symptoms of type 2 diabetes?",
    ]
    predictions = []
    sections = {}
    inspection = {}
    for name, retriever in systems.items():
        predictions.extend(
            run_system(
                questions,
                retrieval_adapter(retriever),
                name,
                config.model_dump(),
                [d.model_dump(mode="json") for d in corpus],
            )
        )
        per_query = [
            {
                "id": q["id"],
                "scores": section_scores(retriever.search(q["question"], top_k=len(chunks)), q),
            }
            for q in judgments
        ]
        for row in per_query:
            rr = row["scores"]["reciprocal_rank_observed"] if row["scores"] else None
            row["first_relevant_rank"] = round(1 / rr) if rr else None
        eligible = [q["scores"] for q in per_query if q["scores"] is not None]
        sections[name] = {
            "eligible": len(eligible),
            "total": len(judgments),
            "metrics": {k: mean(q[k] for q in eligible) for k in eligible[0]},
            "per_query": per_query,
        }
        inspection[name] = {q: preview(retriever.search(q, top_k=3)) for q in manual}
    report = EvaluationAgent().evaluate(
        questions, predictions, corpus=[d.model_dump(mode="json") for d in corpus]
    )
    for row in report["per_question"]:
        rr = row["metrics"].get("reciprocal_rank_observed")
        row["first_relevant_document_rank"] = round(1 / rr) if rr else None
    report["sections"] = sections
    report["manual"] = inspection
    report["model_info"] = dense.model_info
    output = Path("data/reports/milestones_10_12.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("Leakage:", report["leakage_check"]["counts"])
    for group in report["groups"]:
        print(group["system"], group["retrieval_views"])
        print("Sections:", sections[group["system"]]["metrics"])


if __name__ == "__main__":
    main()
