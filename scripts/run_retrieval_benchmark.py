"""Run the frozen development retrieval benchmark on a local corpus and chunks."""

import argparse
import json
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from statistics import mean

from trustmed.evaluation.benchmark_agent import (
    EvaluationAgent,
    read_records,
    retrieval_adapter,
    run_system,
    write_records,
)
from trustmed.evaluation.dev_bridge import convert_dev_questions
from trustmed.evaluation.paired import paired_retrieval_deltas
from trustmed.evaluation.provenance import file_sha256, runtime_versions
from trustmed.evaluation.section_metrics import section_scores
from trustmed.jsonl import read_jsonl
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.config import load_retrieval_config
from trustmed.retrieval.fusion import fuse_rankings
from trustmed.schemas import Chunk, Document


def validate_judgments(original, judgments):
    by_id = {q["id"]: q for q in original}
    if len(by_id) != len(original) or len(judgments) != len(original):
        raise ValueError("question and section judgment counts or IDs differ")
    seen = set()
    for judgment in judgments:
        key = judgment["id"]
        if key in seen or key not in by_id:
            raise ValueError("duplicate or unknown section judgment ID: " + key)
        seen.add(key)
        source = by_id[key]
        if (
            judgment.get("version") != 2
            or judgment["question"] != source["question"]
            or judgment["relevant_documents"] != source["relevant_document_titles"]
        ):
            raise ValueError("section judgment differs from frozen question: " + key)
        if not isinstance(judgment.get("relevant_sections"), list):
            raise ValueError("missing section labels: " + key)


class GraphAugmented:
    def __init__(self, bm25, dense, graph, config, chunk_ids):
        self.chunks = dense.chunks
        self.retrievers = {"bm25": bm25, "dense": dense, "graph": graph}
        self.config = config
        self.chunk_ids = chunk_ids

    def search(self, query, top_k):
        rankings = {
            name: [
                result
                for result in retriever.search(query, self.config.candidate_k)
                if result.chunk_id in self.chunk_ids
            ]
            for name, retriever in self.retrievers.items()
        }
        return fuse_rankings(query, rankings, top_k=top_k, rrf_k=self.config.rrf_k)


def run(args, resources):
    inputs = (args.corpus, args.chunks, args.questions, args.sections, args.config)
    if any(args.output.resolve() == path.resolve() for path in inputs):
        raise ValueError("output must not overwrite an input")
    if args.output.exists():
        raise ValueError("output directory already exists; choose a new run directory")
    config = load_retrieval_config(args.config)
    corpus = list(read_jsonl(args.corpus, Document))
    chunks = list(read_jsonl(args.chunks, Chunk))
    if not corpus or not chunks:
        raise ValueError("benchmark requires a nonempty corpus and chunk set")
    documents_by_id = {document.document_id: document for document in corpus}
    if len(documents_by_id) != len(corpus) or any(
        chunk.document_id not in documents_by_id for chunk in chunks
    ):
        raise ValueError("duplicate documents or chunks without a corpus document")
    if any(
        chunk.metadata.get("parent_document_content_hash")
        != documents_by_id[chunk.document_id].content_hash
        for chunk in chunks
    ):
        raise ValueError("chunk parent hash differs from corpus; regenerate chunks")
    original = read_records(args.questions)
    judgments = read_records(args.sections)
    validate_judgments(original, judgments)
    questions = convert_dev_questions(original, corpus)
    records = [document.model_dump(mode="json") for document in corpus]

    bm25 = BM25Retriever(chunks, config.bm25)
    retrievers = {"bm25": bm25}
    model_info = None
    if any(name in args.systems for name in ("dense", "hybrid", "graph_augmented")):
        from trustmed.retrieval.dense import DenseRetriever

        dense = (
            DenseRetriever.from_artifacts(args.chunks, args.embeddings, config.dense)
            if args.embeddings
            else DenseRetriever(chunks, config.dense)
        )
        dense.build_index()
        model_info = dense.model_info
        retrievers["dense"] = dense
        if "hybrid" in args.systems:
            from trustmed.retrieval.hybrid import HybridRetriever

            retrievers["hybrid"] = HybridRetriever(bm25, dense, **config.hybrid.model_dump())
        if "graph_augmented" in args.systems:
            import yaml

            from trustmed.db.session import session_factory
            from trustmed.knowledge_graph.neo4j_projection import connect, database
            from trustmed.retrieval.graph import GraphRetriever

            concepts = yaml.safe_load(args.mapping.read_text(encoding="utf-8-sig"))["concepts"]
            aliases = {(row["system"], str(row["id"])): row["aliases"] for row in concepts}
            driver = resources.enter_context(connect())
            session = resources.enter_context(session_factory()())
            graph = GraphRetriever(driver, database(), session, aliases)
            retrievers["graph_augmented"] = GraphAugmented(
                bm25, dense, graph, config.hybrid, {chunk.chunk_id for chunk in chunks}
            )

    predictions = []
    section_report = {}
    source_breakdown = {}
    source_by_chunk = {chunk.chunk_id: chunk.source_name for chunk in chunks}
    for name in args.systems:
        retriever = retrievers[name]
        predictions.extend(
            run_system(questions, retrieval_adapter(retriever), name, config.model_dump(), records)
        )
        rows = []
        sources = Counter()
        for judgment in judgments:
            results = retriever.search(judgment["question"], top_k=len(chunks))
            sources.update(
                source_by_chunk[result.chunk_id] for result in results[: max(config.evaluation.ks)]
            )
            scores = section_scores(
                results,
                judgment,
                config.evaluation.ks,
            )
            rows.append({"question_id": judgment["id"], "metrics": scores})
        eligible = [row["metrics"] for row in rows if row["metrics"] is not None]
        source_breakdown[name] = dict(sources)
        section_report[name] = {
            "judged": len(eligible),
            "total": len(rows),
            "coverage": len(eligible) / len(rows),
            "metrics": {key: mean(row[key] for row in eligible) for key in eligible[0]}
            if eligible
            else {},
            "per_question": rows,
        }

    report = EvaluationAgent(
        tuple(config.evaluation.ks), args.seed, args.bootstrap_samples
    ).evaluate(questions, predictions, records)
    report["sections"] = section_report
    report["corpus"] = {
        "documents_by_source": dict(Counter(doc.source_name for doc in corpus)),
        "topics": dict(
            Counter(topic for doc in corpus for topic in doc.metadata.get("topics", []))
        ),
        "documents": len(corpus),
        "chunks": len(chunks),
        "documents_bytes": args.corpus.stat().st_size,
        "chunks_bytes": args.chunks.stat().st_size,
        "embedding_bytes": {
            name: (args.embeddings / name).stat().st_size
            for name in ("vectors.npy", "metadata.jsonl", "manifest.json")
        }
        if args.embeddings
        else None,
        "top_k_sources": source_breakdown,
    }
    report["paired_deltas"] = paired_retrieval_deltas(
        questions,
        report,
        ("precision@1", "recall@1", "reciprocal_rank_observed"),
        seed=args.seed,
        samples=args.bootstrap_samples,
    )
    report["benchmark_inputs"] = {str(path): file_sha256(path) for path in inputs}
    report["runtime"] = runtime_versions()
    if model_info is not None:
        report["model_info"] = model_info
    args.output.mkdir(parents=True)
    write_records(questions, args.output / "questions.jsonl")
    write_records(predictions, args.output / "predictions.jsonl")
    (args.output / "report.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    print(f"Saved {len(questions)} questions and {len(predictions)} predictions to {args.output}")
    for group in report["groups"]:
        scores = group["retrieval_views"]["all_queries"]
        print(
            group["system"],
            "P@1:",
            scores.get("precision@1"),
            "observed MRR:",
            scores["reciprocal_rank_observed"],
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--corpus", type=Path, default=Path("data/cleaned/medlineplus_documents.jsonl")
    )
    parser.add_argument("--chunks", type=Path, default=Path("data/chunks/medlineplus_chunks.jsonl"))
    parser.add_argument(
        "--questions", type=Path, default=Path("data/eval/dev_retrieval_questions.jsonl")
    )
    parser.add_argument(
        "--sections", type=Path, default=Path("data/eval/dev_retrieval_judgments_v2.jsonl")
    )
    parser.add_argument("--config", type=Path, default=Path("configs/retrieval.yaml"))
    parser.add_argument(
        "--systems",
        nargs="+",
        choices=("bm25", "dense", "hybrid", "graph_augmented"),
        default=["bm25"],
    )
    parser.add_argument("--embeddings", type=Path)
    parser.add_argument("--mapping", type=Path, default=Path("configs/terminology_demo.yaml"))
    parser.add_argument("--seed", type=int, default=573)
    parser.add_argument("--bootstrap-samples", type=int, default=1000)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if len(set(args.systems)) != len(args.systems):
        parser.error("system names must be unique")
    try:
        with ExitStack() as resources:
            run(args, resources)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
