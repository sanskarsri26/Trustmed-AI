"""Search PostgreSQL-backed chunks with the existing retrievers."""

import argparse
import json
from pathlib import Path

from sqlalchemy.exc import OperationalError

from trustmed.db.loading import load_saved_dense, load_verified_chunks
from trustmed.db.repositories import CorpusRepository
from trustmed.db.session import database_engine, session_factory
from trustmed.retrieval.bm25 import BM25Retriever
from trustmed.retrieval.config import load_retrieval_config
from trustmed.retrieval.hybrid import HybridRetriever


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release-id", default="expanded-841469")
    parser.add_argument("--retriever", choices=("bm25", "dense", "hybrid"), default="bm25")
    parser.add_argument("--artifact-id")
    parser.add_argument("--artifact-dir", type=Path, help="Alternate location of registered files")
    parser.add_argument("--config", type=Path, default=Path("configs/retrieval.yaml"))
    parser.add_argument("--query", required=True)
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()
    if args.top_k < 1 or not args.query.strip():
        parser.error("A nonempty query and positive top-k are required")
    try:
        config = load_retrieval_config(args.config)
        engine = database_engine()
        try:
            with session_factory(engine)() as session:
                repository = CorpusRepository(session)
                if args.retriever == "bm25":
                    chunks, _ = load_verified_chunks(repository, args.release_id)
                    retriever = BM25Retriever(chunks, config.bm25)
                else:
                    dense = load_saved_dense(
                        repository,
                        args.release_id,
                        args.artifact_id,
                        config.dense,
                        artifact_dir=args.artifact_dir,
                    )
                    retriever = (
                        dense
                        if args.retriever == "dense"
                        else HybridRetriever(
                            BM25Retriever(dense.chunks, config.bm25),
                            dense,
                            **config.hybrid.model_dump(),
                        )
                    )
        finally:
            engine.dispose()
        hits = retriever.search(args.query, args.top_k)
    except OperationalError:
        parser.error("PostgreSQL connection failed. Check the engine and database environment.")
    except (OSError, ValueError, KeyError, TypeError, ImportError, RuntimeError) as exc:
        parser.error(str(exc))
    for hit in hits:
        print(json.dumps(hit.model_dump(mode="json")))


if __name__ == "__main__":
    main()
