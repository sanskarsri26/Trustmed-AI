"""Run the frozen route pilot and prepare blinded top-10 passage review sheets."""

import argparse
import hashlib
import json
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean

from trustmed.evaluation.benchmark_agent import (
    EvaluationAgent,
    read_records,
    retrieval_adapter,
    run_system,
    validate_questions,
    write_records,
)
from trustmed.evaluation.paired import paired_retrieval_deltas
from trustmed.jsonl import read_jsonl
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.config import load_retrieval_config
from trustmed.retrieval.dense import DenseRetriever
from trustmed.retrieval.hybrid import HybridRetriever
from trustmed.schemas import Chunk, Document


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_pilot(questions, documents, chunks):
    validate_questions(questions)
    if len(questions) != 120 or len(documents) != 120:
        raise ValueError("pilot must have 120 questions and source documents")
    if {split: sum(q["split"] == split for q in questions) for split in ("dev", "test")} != {
        "dev": 40,
        "test": 80,
    }:
        raise ValueError("pilot split must be 40 dev / 80 test")
    if any(
        sum(q.get("route") == route for q in questions) != 40
        for route in ("drug", "clinical", "lab")
    ):
        raise ValueError("pilot requires 40 questions in each route")
    by_id = {document.document_id: document for document in documents}
    if len(by_id) != len(documents) or len({q["source_url"] for q in questions}) != 120:
        raise ValueError("duplicate source document or URL")
    if any(
        q.get("judgment_status") != "source_link_proxy_unreviewed"
        or len(q["relevant_document_ids"]) != 1
        or q["relevant_document_ids"][0] not in by_id
        or by_id[q["relevant_document_ids"][0]].metadata.get("original_url") != q["source_url"]
        for q in questions
    ):
        raise ValueError("source-linked proxy judgments differ from frozen documents")
    if any(
        chunk.document_id not in by_id
        or chunk.metadata.get("parent_document_content_hash")
        != by_id[chunk.document_id].content_hash
        for chunk in chunks
    ):
        raise ValueError("orphaned or stale chunks")


def proxy_route_groups(report, questions):
    """Summarize the source-link proxy within each frozen split and route."""
    question_meta = {row["id"]: row for row in questions}
    rows = report["per_question"]
    output = []
    for split in ("dev", "test"):
        for route in ("clinical", "drug", "lab"):
            for system in ("bm25", "dense", "hybrid"):
                subset = [
                    row["metrics"]
                    for row in rows
                    if row["system"] == system
                    and question_meta[row["question_id"]]["split"] == split
                    and question_meta[row["question_id"]]["route"] == route
                ]
                if not subset:
                    continue
                output.append(
                    {
                        "split": split,
                        "route": route,
                        "system": system,
                        "n": len(subset),
                        "metrics": {
                            key: mean(row[key] for row in subset)
                            for key in ("precision@1", "recall@5", "reciprocal_rank_observed")
                        },
                    }
                )
    return output


def run(args):
    if args.output.exists():
        raise ValueError("output directory already exists")
    paths = {
        name: args.data / name
        for name in ("documents.jsonl", "chunks.jsonl", "questions.jsonl", "manifest.json")
    }
    documents = list(read_jsonl(paths["documents.jsonl"], Document))
    chunks = list(read_jsonl(paths["chunks.jsonl"], Chunk))
    questions = read_records(paths["questions.jsonl"])
    validate_pilot(questions, documents, chunks)
    manifest = json.loads(paths["manifest.json"].read_text())
    if manifest.get("protocol") != "route-pilot-v1-source-link-proxy":
        raise ValueError("wrong pilot manifest")
    if (
        manifest.get("frozen_questions_sha256") != sha256(paths["questions.jsonl"])
        or sha256(args.frozen_questions) != manifest["frozen_questions_sha256"]
    ):
        raise ValueError("pilot questions differ from the frozen question file")
    config = load_retrieval_config(args.config)
    bm25 = BM25Retriever(chunks, config.bm25)
    dense = DenseRetriever(chunks, config.dense)
    dense.build_index()
    systems = {
        "bm25": bm25,
        "dense": dense,
        "hybrid": HybridRetriever(bm25, dense, **config.hybrid.model_dump()),
    }
    corpus = [document.model_dump(mode="json") for document in documents]
    predictions = []
    pooled = {}
    rankings = defaultdict(dict)
    for system_name, retriever in systems.items():
        predictions.extend(
            run_system(
                questions,
                retrieval_adapter(retriever),
                system_name,
                {
                    "task": "retrieval",
                    "pilot": "route-pilot-v1",
                    "retrieval_config": config.model_dump(),
                },
                corpus,
            )
        )
        for question in questions:
            hits = retriever.search(question["question"], top_k=10)
            rankings[question["id"]][system_name] = [hit.chunk_id for hit in hits]
            for hit in hits:
                if hit.evidence is None:
                    continue
                key = (question["id"], hit.chunk_id)
                if key not in pooled:
                    pooled[key] = {
                        "case_id": "case-"
                        + hashlib.sha256("|".join(key).encode()).hexdigest()[:20],
                        "question_id": question["id"],
                        "route": question["route"],
                        "split": question["split"],
                        "question": question["question"],
                        "chunk_id": hit.chunk_id,
                        "document_id": hit.evidence.document_id,
                        "title": hit.evidence.title,
                        "passage": hit.evidence.passage_text,
                        "url": hit.evidence.url,
                    }
    report = EvaluationAgent((1, 5, 10), args.seed, args.bootstrap_samples).evaluate(
        questions, predictions, corpus
    )
    report["paired_proxy_deltas"] = paired_retrieval_deltas(
        questions,
        report,
        ("precision@1", "recall@5", "reciprocal_rank_observed"),
        seed=args.seed,
        samples=args.bootstrap_samples,
    )
    report["proxy_route_groups"] = proxy_route_groups(report, questions)
    report["judgment_status"] = "source_link_proxy_unreviewed"
    report["passage_review_status"] = "awaiting_two_independent_reviewers"
    report["pilot_manifest"] = manifest
    report["inputs_sha256"] = {
        str(path): sha256(path) for path in (*paths.values(), args.config, args.frozen_questions)
    }
    report["model_info"] = dense.model_info
    pool_rows = sorted(pooled.values(), key=lambda row: row["case_id"])
    review_rows = [
        {key: value for key, value in row.items() if key not in {"document_id", "chunk_id"}}
        | {"relevance": None}
        for row in pool_rows
    ]
    args.output.mkdir(parents=True)
    write_records(predictions, args.output / "predictions.jsonl")
    write_records(pool_rows, args.output / "pool.jsonl")
    write_records(
        [{"question_id": key, "systems": value} for key, value in sorted(rankings.items())],
        args.output / "rankings.jsonl",
    )
    for reviewer, seed_offset in ((1, 1), (2, 2)):
        shuffled = list(review_rows)
        random.Random(args.seed + seed_offset).shuffle(shuffled)
        write_records(shuffled, args.output / f"reviewer_{reviewer}.template.jsonl")
    (args.output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"Saved {len(questions)} questions, {len(pool_rows)} pooled passages to {args.output}")
    for group in report["groups"]:
        view = group["retrieval_views"]["all_queries"]
        print(group["dataset"], group["split"], group["system"], "proxy P@1", view["precision@1"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data/benchmarks/route_pilot_v1"))
    parser.add_argument("--config", type=Path, default=Path("configs/retrieval.yaml"))
    parser.add_argument(
        "--frozen-questions", type=Path, default=Path("data/eval/route_pilot_v1.jsonl")
    )
    parser.add_argument("--seed", type=int, default=573)
    parser.add_argument("--bootstrap-samples", type=int, default=500)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        run(args)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
