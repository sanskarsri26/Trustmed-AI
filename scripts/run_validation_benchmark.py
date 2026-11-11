"""Score only reviewed, snapshot-bound validation judgments; never run test queries."""

import argparse
import json
import subprocess
from pathlib import Path

from trustmed.evaluation.benchmark_agent import (
    EvaluationAgent,
    check_leakage,
    fingerprint,
    retrieval_adapter,
    run_system,
    write_records,
)
from trustmed.evaluation.paired import paired_retrieval_deltas
from trustmed.evaluation.provenance import file_sha256, runtime_versions
from trustmed.evaluation.releases import select_for_scoring, verify_release
from trustmed.evaluation.section_metrics import snapshot_section_title
from trustmed.jsonl import read_jsonl
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.config import load_retrieval_config
from trustmed.schemas import Chunk, Document


def section_id(document_id, title):
    # Preserve the complete section path. Splitting hierarchical headings creates
    # extra ranks that were never retrieved. Document IDs avoid title collisions.
    return fingerprint([document_id, title])


def validate_snapshot(rows, documents, chunks):
    by_id = {d.document_id: d for d in documents}
    if not documents or len(by_id) != len(documents) or not chunks:
        raise ValueError("Need a nonempty corpus with unique document IDs and chunks")
    if len({c.chunk_id for c in chunks}) != len(chunks):
        raise ValueError("Duplicate chunk IDs")
    for chunk in chunks:
        parent = by_id.get(chunk.document_id)
        if parent is None or (
            chunk.metadata.get("parent_document_content_hash") != parent.content_hash
        ):
            raise ValueError("Chunk parent missing or content hash differs")
    available = {(c.document_id, snapshot_section_title(c.metadata)) for c in chunks}
    for q in rows:
        if set(q.relevant_document_ids) - by_id.keys():
            raise ValueError(f"{q.id}: judged document absent from corpus")
        if not q.relevant_sections:
            raise ValueError(f"{q.id}: section judgments required for validation")
        if any((s.document_id, s.section_title) not in available for s in q.relevant_sections):
            raise ValueError(f"{q.id}: judged section absent from chunk snapshot")


def verify_review(root, manifest, rows, corpus_path, chunks_path):
    if "review_sha256" not in manifest:
        raise ValueError("Release requires a frozen review.json audit record")
    review = json.loads((root / "review.json").read_text(encoding="utf-8"))
    for field in ("reviewer", "method"):
        if not isinstance(review.get(field), str) or not review[field].strip():
            raise ValueError(f"Review requires {field}")
    if review.get("corpus_sha256") != file_sha256(corpus_path) or review.get(
        "chunks_sha256"
    ) != file_sha256(chunks_path):
        raise ValueError("Review is bound to a different corpus/chunk snapshot")
    decisions = review.get("questions", {})
    for q in rows:
        decision = decisions.get(q.id, {})
        if (
            decision.get("status") != "reviewed"
            or not decision.get("rationale")
            or not decision.get("evidence")
            or decision.get("unresolved_disputes") != []
        ):
            raise ValueError(f"{q.id}: missing evidence/rationale or unresolved review")
    return review


def section_evaluation(rows, predictions, documents, evaluator):
    questions = []
    for q in rows:
        record = q.benchmark_record()
        record.pop("relevance_grades", None)
        record["relevant_document_ids"] = [
            section_id(s.document_id, s.section_title) for s in q.relevant_sections
        ]
        if all(s.grade is not None for s in q.relevant_sections):
            record["relevance_grades"] = {
                section_id(s.document_id, s.section_title): s.grade for s in q.relevant_sections
            }
        questions.append(record)
    section_predictions = []
    for prediction in predictions:
        ranked = []
        for item in prediction.get("evidence", []):
            title = snapshot_section_title(item.get("metadata") or {})
            key = section_id(item["document_id"], title)
            if key not in ranked:
                ranked.append(key)
        section_predictions.append({**prediction, "retrieved_document_ids": ranked})
    report = evaluator.evaluate(questions, section_predictions, documents)
    return questions, report


def run(args):
    if args.output.exists():
        raise ValueError("Choose a fresh output directory")
    # Verification and leakage checks happen before loading a model or searching.
    manifest, all_rows = verify_release(args.release)
    rows = select_for_scoring(all_rows, "validation")
    documents = list(read_jsonl(args.corpus, Document))
    chunks = list(read_jsonl(args.chunks, Chunk))
    validate_snapshot(rows, documents, chunks)
    review = verify_review(args.release, manifest, rows, args.corpus, args.chunks)
    corpus = [d.model_dump(mode="json") for d in documents]
    leakage = check_leakage([q.benchmark_record() for q in all_rows], corpus)
    if leakage["status"] == "REVIEW":
        # Acknowledgments are frozen with the judgments and bound to the snapshot.
        if review.get("accepted_leakage_findings") != leakage["findings"] or not review.get(
            "leakage_rationale"
        ):
            raise ValueError("REVIEW: inspect and freeze leakage dispositions before running")
    config = load_retrieval_config(args.config)
    evaluator = EvaluationAgent(tuple(config.evaluation.ks), args.seed, args.bootstrap_samples)
    questions = [q.benchmark_record() for q in rows]
    from trustmed.retrieval.dense import DenseRetriever
    from trustmed.retrieval.hybrid import HybridRetriever

    bm25 = BM25Retriever(chunks, config.bm25)
    dense = (
        DenseRetriever.from_artifacts(args.chunks, args.embeddings, config.dense)
        if args.embeddings
        else DenseRetriever(chunks, config.dense)
    )
    dense.build_index()
    systems = {
        "bm25": bm25,
        "dense": dense,
        "hybrid": HybridRetriever(bm25, dense, **config.hybrid.model_dump()),
    }
    settings = {
        **config.model_dump(),
        "ranking_depth": len(chunks),
        "storage": "file",
        "corpus_encoding": "saved" if args.embeddings else "on_demand",
        "hybrid_effective_candidate_depth": min(
            len(chunks), max(config.hybrid.candidate_k, len(chunks) + 1)
        ),
    }
    predictions = []
    for name, retriever in systems.items():
        predictions.extend(
            run_system(questions, retrieval_adapter(retriever), name, settings, corpus)
        )
    report = evaluator.evaluate(questions, predictions, corpus)
    section_questions, sections = section_evaluation(rows, predictions, corpus, evaluator)
    metrics = [
        f"{metric}@{k}" for metric in ("precision", "recall", "ndcg") for k in config.evaluation.ks
    ] + ["reciprocal_rank_observed"]
    for qs, result in ((questions, report), (section_questions, sections)):
        result["paired_deltas"] = paired_retrieval_deltas(
            qs, result, metrics, seed=args.seed, samples=args.bootstrap_samples
        )
    report["sections"] = sections
    report["evaluation_release"] = manifest
    report["release_leakage"] = leakage
    report["review"] = review
    report["model_info"] = dense.model_info
    report["runtime"] = runtime_versions()
    source_root = Path(__file__).resolve().parents[1]
    source_paths = sorted((source_root / "src/trustmed").rglob("*.py")) + [Path(__file__)]
    paths = [args.corpus, args.chunks, args.config, *source_paths]
    if args.embeddings:
        paths.extend(
            args.embeddings / name for name in ("manifest.json", "metadata.jsonl", "vectors.npy")
        )
    report["benchmark_inputs"] = {str(p): file_sha256(p) for p in paths}
    report["source_revision"] = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], text=True
    ).strip()
    report["working_tree_status"] = subprocess.check_output(
        ["git", "status", "--porcelain"], text=True
    ).splitlines()
    report["limitations"].extend(
        [
            "Validation is a small pilot; intervals do not establish system superiority.",
            "Paired percentile bootstrap resamples questions, not chunks; failures count as zero.",
            "Sections use exact document ID/full path, deduplicated by first occurrence.",
            "Missing section titles form one [unsectioned] region per document.",
            "Section relevance is region-level; a hit may retrieve a different chunk "
            "in that region.",
            "MRR is observed at the recorded ranking depth. Hybrid expands candidates with top_k.",
            "nDCG uses binary gain unless explicit reviewed grades are present.",
            "Test questions are used for release verification/leakage checks only.",
            "NFCorpus is a separate external benchmark and is not aggregated here.",
        ]
    )
    args.output.mkdir(parents=True)
    # Preserve evaluator/runtime source even when this run precedes a commit.
    for path in source_paths:
        destination = args.output / "source" / path.resolve().relative_to(source_root)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(path.read_bytes())
    write_records(predictions, args.output / "predictions.jsonl")
    (args.output / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(
        f"Validation only: {len(questions)} questions, {len(predictions)} predictions; "
        f"{args.output}"
    )
    return int(any(p.get("error") for p in predictions))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", type=Path, required=True)
    parser.add_argument(
        "--corpus", type=Path, default=Path("data/cleaned/expanded_documents.jsonl")
    )
    parser.add_argument("--chunks", type=Path, default=Path("data/chunks/expanded_chunks.jsonl"))
    parser.add_argument("--config", type=Path, default=Path("configs/retrieval.yaml"))
    parser.add_argument("--embeddings", type=Path)
    parser.add_argument("--seed", type=int, default=573)
    parser.add_argument("--bootstrap-samples", type=int, default=1000)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        return run(args)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
