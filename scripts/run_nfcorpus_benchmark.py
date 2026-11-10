"""Score BM25, dense, and hybrid retrieval on the official NFCorpus test split."""

import argparse
import hashlib
import json
import platform
import time
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from trustmed.evaluation.benchmark_agent import (
    EvaluationAgent,
    fingerprint,
    read_records,
    retrieval_adapter,
    run_system,
    write_records,
)
from trustmed.evaluation.paired import paired_retrieval_deltas
from trustmed.jsonl import read_jsonl
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.config import load_retrieval_config
from trustmed.schemas import Chunk, Document


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def installed_versions():
    packages = ("trustmed-ai", "numpy", "pydantic", "torch", "sentence-transformers")
    result = {}
    for package in packages:
        try:
            result[package] = version(package)
        except PackageNotFoundError:
            result[package] = None
    return {"python": platform.python_version(), "packages": result}


def run(args):
    if args.output.exists():
        raise ValueError("output directory already exists")
    if args.max_chunks < max(args.ks):
        raise ValueError("max-chunks must be at least the largest metric cutoff")
    paths = {
        name: args.data / name
        for name in ("documents.jsonl", "chunks.jsonl", "questions.jsonl", "manifest.json")
    }
    manifest = json.loads(paths["manifest.json"].read_text())
    if manifest.get("dataset") != "BEIR NFCorpus" or manifest.get("split") != "test":
        raise ValueError("expected a prepared NFCorpus test split")
    documents = list(read_jsonl(paths["documents.jsonl"], Document))
    chunks = list(read_jsonl(paths["chunks.jsonl"], Chunk))
    questions = read_records(paths["questions.jsonl"])
    if (len(documents), len(chunks), len(questions)) != (
        manifest["documents"],
        manifest["chunks"],
        manifest["questions"],
    ):
        raise ValueError("prepared data counts differ from manifest")
    document_hashes = {document.document_id: document.content_hash for document in documents}
    if len(document_hashes) != len(documents) or any(
        chunk.document_id not in document_hashes
        or chunk.metadata.get("parent_document_content_hash") != document_hashes[chunk.document_id]
        for chunk in chunks
    ):
        raise ValueError("chunk/document identity or parent hash mismatch")
    if any(set(q["relevant_document_ids"]) - document_hashes.keys() for q in questions):
        raise ValueError("test qrel points outside the corpus")
    config = load_retrieval_config(args.config)
    build_ms = {}
    model_info = None
    corpus = [document.model_dump(mode="json") for document in documents]
    if args.predictions:
        predictions = read_records(args.predictions)
        if args.previous_report:
            previous = json.loads(args.previous_report.read_text())
            if (
                previous.get("predictions_sha256") != fingerprint(predictions)
                or previous.get("benchmark_sha256") != fingerprint(questions)
                or previous.get("inputs_sha256", {}).get(str(args.config)) != sha256(args.config)
            ):
                raise ValueError("previous report does not match predictions, questions, or config")
            model_info = previous.get("model_info")
            build_ms = previous.get("index_build_ms", {})
    else:
        build_start = time.perf_counter()
        bm25 = BM25Retriever(chunks, config.bm25)
        build_ms["bm25"] = (time.perf_counter() - build_start) * 1000
        retrievers = {"bm25": bm25}
        if any(name in args.systems for name in ("dense", "hybrid")):
            from trustmed.retrieval.dense import DenseRetriever

            dense = DenseRetriever(chunks, config.dense)
            build_start = time.perf_counter()
            dense.build_index()
            build_ms["dense"] = (time.perf_counter() - build_start) * 1000
            model_info = dense.model_info
            retrievers["dense"] = dense
            if "hybrid" in args.systems:
                from trustmed.retrieval.hybrid import HybridRetriever

                retrievers["hybrid"] = HybridRetriever(bm25, dense, **config.hybrid.model_dump())
                build_ms["hybrid"] = build_ms["bm25"] + build_ms["dense"]
        predictions = []
        for name in args.systems:
            predictions.extend(
                run_system(
                    questions,
                    retrieval_adapter(
                        retrievers[name], max_chunks=args.max_chunks, evidence_limit=0
                    ),
                    name,
                    {
                        "task": "retrieval",
                        "retrieval_config": config.model_dump(),
                        "max_chunks": args.max_chunks,
                    },
                    corpus,
                )
            )
    report = EvaluationAgent(tuple(args.ks), args.seed, args.bootstrap_samples).evaluate(
        questions, predictions, corpus
    )
    report["paired_deltas"] = paired_retrieval_deltas(
        questions,
        report,
        ("precision@1", "ndcg@10", "map@100", "recall@100"),
        seed=args.seed,
        samples=args.bootstrap_samples,
    )
    report["dataset_manifest"] = manifest
    inputs = [*paths.values(), args.config]
    if args.predictions:
        inputs.append(args.predictions)
    report["inputs_sha256"] = {str(path): sha256(path) for path in inputs}
    report["runtime"] = installed_versions()
    report["index_build_ms"] = build_ms or None
    report["retrieval_protocol"] = {
        "ranking_unit": "unique document IDs ordered by first chunk hit",
        "max_chunks": args.max_chunks,
        "evidence_saved_per_query": 0,
        "relevance": "positive graded test qrels; no train/dev qrels passed to adapters",
    }
    if model_info is not None:
        report["model_info"] = model_info
    scores_by_key = {
        (row["system"], row["question_id"]): row["metrics"] for row in report["per_question"]
    }
    by_id = {question["id"]: question for question in questions}
    diagnostics = []
    for prediction in predictions:
        question = by_id[prediction["question_id"]]
        ranking = prediction.get("retrieved_document_ids", [])
        relevant = set(question["relevant_document_ids"])
        diagnostics.append(
            {
                "system": prediction["system"],
                "question_id": question["id"],
                "question": question["question"],
                "relevant_count": len(relevant),
                "first_relevant_rank": next(
                    (
                        rank
                        for rank, document_id in enumerate(ranking, 1)
                        if document_id in relevant
                    ),
                    None,
                ),
                "top_10_document_ids": ranking[:10],
                "ndcg@10": scores_by_key[(prediction["system"], question["id"])].get("ndcg@10"),
                "error": prediction.get("error"),
            }
        )
    args.output.mkdir(parents=True)
    write_records(predictions, args.output / "predictions.jsonl")
    write_records(diagnostics, args.output / "diagnostics.jsonl")
    (args.output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"Saved {len(predictions)} predictions to {args.output}")
    for group in report["groups"]:
        values = group["retrieval_views"]["all_queries"]
        print(
            group["system"],
            "nDCG@10:",
            values.get("ndcg@10"),
            "Recall@100:",
            values.get("recall@100"),
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data/benchmarks/nfcorpus_test"))
    parser.add_argument("--config", type=Path, default=Path("configs/retrieval.yaml"))
    parser.add_argument(
        "--predictions", type=Path, help="rescore saved predictions without retrieval"
    )
    parser.add_argument(
        "--previous-report", type=Path, help="carry matching model provenance into a rescore"
    )
    parser.add_argument(
        "--systems", nargs="+", choices=("bm25", "dense", "hybrid"), default=["bm25"]
    )
    parser.add_argument("--max-chunks", type=int, default=1000)
    parser.add_argument("--ks", nargs="+", type=int, default=[1, 3, 5, 10, 100])
    parser.add_argument("--bootstrap-samples", type=int, default=500)
    parser.add_argument("--seed", type=int, default=573)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if len(args.systems) != len(set(args.systems)):
        parser.error("system names must be unique")
    if args.previous_report and not args.predictions:
        parser.error("--previous-report requires --predictions")
    try:
        run(args)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
