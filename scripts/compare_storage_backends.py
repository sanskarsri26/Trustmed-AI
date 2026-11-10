"""Check database/file parity and optionally compare real saved-vector rankings."""

import json
from pathlib import Path

from sqlalchemy.exc import OperationalError

from trustmed.db import models as db
from trustmed.db.import_options import parser_for_import
from trustmed.db.importer import prepare_import
from trustmed.db.loading import load_saved_dense, load_verified_chunks
from trustmed.db.repositories import CorpusRepository
from trustmed.db.session import database_engine, session_factory
from trustmed.evaluation.benchmark_agent import check_leakage, fingerprint, read_records
from trustmed.evaluation.releases import select_for_scoring, verify_release
from trustmed.jsonl import read_jsonl
from trustmed.retrieval.batch_embeddings import chunks_from
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.config import load_retrieval_config
from trustmed.retrieval.dense import DenseRetriever
from trustmed.retrieval.embeddings import SentenceTransformerEncoder
from trustmed.retrieval.hybrid import HybridRetriever
from trustmed.schemas import Document


def require_equal(label, a, b):
    if a != b:
        raise ValueError(f"Storage parity failed: {label}")


def compare_rankings(questions, files, stored):
    counts = {}
    for mode, left in files.items():
        right = stored[mode]
        for q in questions:
            depth = max(1, len(left.chunks))
            a = left.search(q.question, depth)
            b = right.search(q.question, depth)
            require_equal(f"{mode}/{q.id} full results", a, b)
        counts[mode] = len(questions)
    return counts


def main():
    parser = parser_for_import(__doc__)
    parser.add_argument("--rankings", action="store_true", help="Run real Dense and Hybrid queries")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.dry_run or args.output.exists():
        parser.error("Parity requires a database and a fresh output path")
    try:
        config = load_retrieval_config(args.config)
        prepared = prepare_import(args, config.dense)
        source_release = prepared[db.corpus_releases][0]
        registration = prepared[db.embedding_artifacts][0]
        eval_manifest, questions = verify_release(args.evaluation)
        dev = select_for_scoring(questions, "dev")
        leakage = check_leakage(
            [q.benchmark_record() for q in questions], read_records(args.documents)
        )
        file_chunks = list(chunks_from(args.chunks))
        file_docs = list(read_jsonl(args.documents, Document))
        engine = database_engine()
        try:
            with session_factory(engine)() as session:
                repo = CorpusRepository(session)
                database_chunks, release = load_verified_chunks(repo, args.release_id)
                for field, value in source_release.items():
                    require_equal(f"release {field}", value, release[field])
                require_equal("ordered chunks and provenance", file_chunks, database_chunks)
                require_equal(
                    "ordered cleaned documents", file_docs, repo.list_documents(args.release_id)
                )
                raw = {d.document_id: d for d in read_jsonl(args.raw, Document)}
                require_equal(
                    "raw documents and provenance",
                    raw,
                    {d.document_id: d for d in repo.list_documents(args.release_id, raw=True)},
                )
                require_equal(
                    "corpus fingerprint",
                    release["fingerprint"],
                    fingerprint(
                        [d.model_dump(mode="json") for d in repo.list_documents(args.release_id)]
                    ),
                )
                stored_eval = repo.get_evaluation_release(eval_manifest["eval_version"])
                if stored_eval is None:
                    raise ValueError("Evaluation release is not registered")
                require_equal("evaluation manifest", eval_manifest, stored_eval["details"])
                require_equal(
                    "evaluation fingerprint", eval_manifest["sha256"], stored_eval["fingerprint"]
                )
                require_equal(
                    "evaluation questions and judgments",
                    questions,
                    repo.list_evaluation_questions(eval_manifest["eval_version"]),
                )
                saved = repo.get_embedding_artifact(args.release_id, registration["id"])
                if saved is None:
                    raise ValueError("Embedding artifact is not registered")
                for field, value in registration.items():
                    require_equal(f"artifact {field}", value, saved[field])
                database_dense = load_saved_dense(
                    repo,
                    args.release_id,
                    registration["id"],
                    config.dense,
                )
        finally:
            engine.dispose()

        file_bm25 = BM25Retriever(file_chunks, config.bm25)
        db_bm25 = BM25Retriever(database_chunks, config.bm25)
        files, stored = {"bm25": file_bm25}, {"bm25": db_bm25}
        if args.rankings:
            encoder = SentenceTransformerEncoder(config.dense)
            file_dense = DenseRetriever.from_artifacts(
                args.chunks, args.embeddings, config.dense, encoder=encoder
            )
            database_dense.encoder = encoder
            files.update(
                dense=file_dense,
                hybrid=HybridRetriever(file_bm25, file_dense, **config.hybrid.model_dump()),
            )
            stored.update(
                dense=database_dense,
                hybrid=HybridRetriever(db_bm25, database_dense, **config.hybrid.model_dump()),
            )
        report = {
            "release_id": args.release_id,
            "corpus_fingerprint": release["fingerprint"],
            "chunk_file_sha256": release["chunk_file_hash"],
            "document_count": len(file_docs),
            "chunk_count": len(file_chunks),
            "ordered_storage_parity": True,
            "evaluation_release": eval_manifest,
            "embedding_artifact_id": registration["id"],
            "full_ranking_matches": compare_rankings(dev, files, stored),
            "development_questions": len(dev),
            "leakage": leakage,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2, allow_nan=False)
            handle.write("\n")
        print(json.dumps(report, indent=2))
    except OperationalError:
        parser.error("PostgreSQL connection failed. Check the engine and database environment.")
    except (OSError, ValueError, KeyError, TypeError, ImportError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
