"""Validate the minimized, local-only Druglib experience release."""

import numpy as np
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError

from trustmed.db.experience import chunks, documents
from trustmed.db.session import database_engine, session_factory
from trustmed.ingestion.experience import digest
from trustmed.latency import startup_stage
from trustmed.retrieval.batch_embeddings import load_corpus_embeddings
from trustmed.retrieval.dense import DenseRetriever
from trustmed.retrieval.experience import PatientExperienceRetriever
from trustmed.schemas import Chunk, Document
from trustmed.schemas.common import SourceType

MINIMIZED_SCHEMA = "experience_druglib_v1_minimized"
DRUGLIB_DOI = "https://doi.org/10.24432/C55G6J"


@startup_stage
def load_minimized_experiences(config, chunk_file, embeddings):
    """Bind a validated snapshot to an explicitly isolated PostgreSQL schema."""
    engine = database_engine().execution_options(schema_translate_map={None: MINIMIZED_SCHEMA})
    try:
        with session_factory(engine)() as session:
            session.execute(text("SET TRANSACTION READ ONLY"))
            rows = session.execute(select(chunks.c.chunk_id, chunks.c.document_id, chunks.c.record))
            canonical = []
            for key, parent_key, record in rows:
                chunk = Chunk.model_validate(record)
                if (key, parent_key) != (chunk.chunk_id, chunk.document_id):
                    raise ValueError("Minimized experience chunk IDs differ.")
                canonical.append(chunk)
            parents = {
                key: Document.model_validate(record)
                for key, record in session.execute(
                    select(documents.c.document_id, documents.c.record)
                )
            }
    except (SQLAlchemyError, ValueError):
        raise ValueError("Minimized experience schema is unavailable or invalid.") from None
    finally:
        engine.dispose()

    if set(parents) != {row.document_id for row in canonical}:
        raise ValueError("Minimized experience document and chunk IDs differ.")
    for key, parent in parents.items():
        if parent.document_id != key or digest(parent.raw_text) != parent.content_hash:
            raise ValueError("Minimized experience document content hash or ID differs.")
    for row in canonical:
        parent = parents[row.document_id]
        if (
            row.source_type != SourceType.PATIENT_EXPERIENCE
            or parent.source_type != SourceType.PATIENT_EXPERIENCE
            or row.url != DRUGLIB_DOI
            or parent.url != DRUGLIB_DOI
            or row.metadata.get("classification") != "real_historical_review"
            or parent.metadata.get("classification") != "real_historical_review"
            or row.text not in " ".join(parent.raw_text.split())
        ):
            raise ValueError("Minimized experience chunk provenance differs.")

    try:
        saved, vectors, manifest = load_corpus_embeddings(
            chunk_file,
            embeddings,
            model=config.dense.model_name,
            revision=config.dense.revision,
            normalize=config.dense.normalize_embeddings,
        )
    except (OSError, ValueError, KeyError, TypeError, EOFError):
        raise ValueError(
            "Minimized experience embedding manifest or artifact is invalid."
        ) from None
    if vectors.shape[1] != 768 or not np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-5):
        raise ValueError("Minimized experience vectors must be normalized and 768-dimensional.")
    if {row.chunk_id: row for row in saved} != {row.chunk_id: row for row in canonical}:
        raise ValueError("Minimized experience snapshot differs from PostgreSQL.")
    retriever = PatientExperienceRetriever(canonical, config)
    if len(retriever.bm25.chunks) != len(saved):
        raise ValueError("Minimized experience snapshot contains duplicate review text.")
    retriever.dense = DenseRetriever.from_verified_vectors(saved, vectors, manifest, config.dense)
    return retriever, {
        "schema": MINIMIZED_SCHEMA,
        "documents": len(parents),
        "chunks": len(canonical),
        "dimension": manifest["dimension"],
    }
