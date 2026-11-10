"""Compare on-demand and saved embeddings on the same frozen development split."""

import argparse
import json
from pathlib import Path

from trustmed.evaluation.benchmark_agent import (
    EvaluationAgent,
    check_leakage,
    read_records,
    retrieval_adapter,
    run_system,
)
from trustmed.evaluation.releases import select_for_scoring, verify_release
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.config import load_retrieval_config
from trustmed.retrieval.dense import DenseRetriever
from trustmed.retrieval.embeddings import SentenceTransformerEncoder
from trustmed.retrieval.hybrid import HybridRetriever


def ranking_agreement(predictions, mode, ks):
    left = {p["question_id"]: p for p in predictions if p["system"] == mode + "_on_demand"}
    right = {p["question_id"]: p for p in predictions if p["system"] == mode + "_saved"}
    rows = []
    for key, before in left.items():
        after = right[key]
        if before.get("error") or after.get("error"):
            rows.append({"id": key, "error": [before.get("error"), after.get("error")]})
            continue
        a, b = ([e["chunk_id"] for e in p["evidence"]] for p in (before, after))
        doc_a, doc_b = (p["retrieved_document_ids"] for p in (before, after))
        rows.append(
            {
                "id": key,
                "full_chunk_order_equal": a == b,
                "full_document_order_equal": doc_a == doc_b,
                "top_k_chunk_order_equal": {k: a[:k] == b[:k] for k in ks},
                "top_k_document_order_equal": {k: doc_a[:k] == doc_b[:k] for k in ks},
                "first_chunk_difference": next(
                    (i for i, (x, y) in enumerate(zip(a, b), 1) if x != y),
                    min(len(a), len(b)) + 1 if len(a) != len(b) else None,
                ),
            }
        )
    completed = [row for row in rows if "error" not in row]
    return {
        "complete_pairs": len(completed),
        "total": len(rows),
        "equal_full_chunk_rankings": sum(r["full_chunk_order_equal"] for r in completed),
        "equal_full_document_rankings": sum(r["full_document_order_equal"] for r in completed),
        "equal_top_k_chunk_rankings": {
            k: sum(r["top_k_chunk_order_equal"][k] for r in completed) for k in ks
        },
        "equal_top_k_document_rankings": {
            k: sum(r["top_k_document_order_equal"][k] for r in completed) for k in ks
        },
        "per_query": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chunks", type=Path, default=Path("data/chunks/expanded_chunks.jsonl"))
    parser.add_argument(
        "--corpus", type=Path, default=Path("data/cleaned/expanded_documents.jsonl")
    )
    parser.add_argument("--embeddings", type=Path, required=True)
    parser.add_argument("--release", type=Path, default=Path("data/eval/releases/v1"))
    parser.add_argument("--config", type=Path, default=Path("configs/retrieval.yaml"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output file")
    config = load_retrieval_config(args.config)
    release, rows = verify_release(args.release)
    questions = [q.benchmark_record() for q in select_for_scoring(rows, "dev")]
    corpus = read_records(args.corpus)
    missing = {d for q in questions for d in q["relevant_document_ids"] or []} - {
        d["document_id"] for d in corpus
    }
    if missing:
        parser.error(f"Judged documents absent from corpus: {sorted(missing)}")
    check_leakage([q.benchmark_record() for q in rows], corpus)
    # Validate the saved corpus before loading any model weights.
    saved = DenseRetriever.from_artifacts(args.chunks, args.embeddings, config.dense)
    if {c.document_id for c in saved.chunks} - {d["document_id"] for d in corpus}:
        parser.error("Chunks contain documents not present in the supplied corpus")
    encoder = SentenceTransformerEncoder(config.dense)
    saved.encoder = encoder
    fresh = DenseRetriever(saved.chunks, config.dense, encoder=encoder)
    fresh.build_index()
    bm25 = BM25Retriever(saved.chunks, config.bm25)
    systems = {
        "dense_on_demand": fresh,
        "dense_saved": saved,
        "hybrid_on_demand": HybridRetriever(bm25, fresh, **config.hybrid.model_dump()),
        "hybrid_saved": HybridRetriever(bm25, saved, **config.hybrid.model_dump()),
    }
    settings = config.model_dump()
    predictions = []
    for name, retriever in systems.items():
        predictions.extend(
            run_system(questions, retrieval_adapter(retriever), name, settings, corpus)
        )
    ks = config.evaluation.ks
    report = EvaluationAgent(tuple(ks)).evaluate(questions, predictions, corpus)
    report["evaluation_release"] = release
    report["saved_embedding_manifest"] = json.loads(
        (args.embeddings / "manifest.json").read_text(encoding="utf-8")
    )
    report["agreement"] = {
        mode: ranking_agreement(predictions, mode, ks) for mode in ("dense", "hybrid")
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")
    for mode, summary in report["agreement"].items():
        print(mode, {k: v for k, v in summary.items() if k != "per_query"})
    print(f"Wrote {args.output}")
    return int(any(p.get("error") for p in predictions))


if __name__ == "__main__":
    raise SystemExit(main())
