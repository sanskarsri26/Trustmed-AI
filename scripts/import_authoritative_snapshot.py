"""Register a verified authoritative snapshot and vector artifact in PostgreSQL."""

import argparse
import json
from pathlib import Path

from trustmed.db import models as db
from trustmed.db.repositories import CorpusRepository, import_snapshot
from trustmed.db.session import session_factory
from trustmed.evaluation.benchmark_agent import fingerprint
from trustmed.ingestion.snapshot import HOSTS, validate_snapshot
from trustmed.jsonl import read_jsonl
from trustmed.retrieval.batch_embeddings import file_hash, load_corpus_embeddings
from trustmed.retrieval.config import load_retrieval_config
from trustmed.schemas import Document


def prepare(session, root, embeddings, config, release_id):
    manifest = validate_snapshot(root)
    documents = list(read_jsonl(root / "documents.jsonl", Document))
    chunks, vectors, artifact = load_corpus_embeddings(
        root / "chunks.jsonl",
        embeddings,
        model=config.model_name,
        revision=config.revision,
        normalize=config.normalize_embeddings,
    )
    if vectors.shape[1] != 768:
        raise ValueError("Expected the pinned 768-dimensional encoder")
    repository = CorpusRepository(session)
    sources, document_rows, chunk_rows = {}, [], []
    for document in documents:
        source_type = document.source_type.value
        source_id = fingerprint([document.source_name, source_type])
        sources[source_id] = {
            "id": source_id,
            "name": document.source_name,
            "source_type": source_type,
            "base_url": f"https://{HOSTS[document.source_name]}",
            "details": {},
        }
        existing = repository.get_document(document.document_id)
        if existing:
            if existing != document:
                raise ValueError(f"Existing document differs: {document.document_id}")
            continue
        document_rows.append(
            {
                "document_id": document.document_id,
                "source_id": source_id,
                "title": document.title,
                "url": document.url,
                "source_identifier": document.metadata.get("source_identifier"),
                "retrieved_at": document.retrieved_at,
                "published_at": document.published_at,
                "raw_text": document.raw_text,
                "cleaned_text": document.raw_text,
                "original_content_hash": document.content_hash,
                "cleaned_content_hash": document.content_hash,
                "raw_details": document.metadata,
                "details": document.metadata,
            }
        )
    for chunk in chunks:
        existing = repository.get_chunk(chunk.chunk_id)
        if existing:
            if existing != chunk:
                raise ValueError(f"Existing chunk differs: {chunk.chunk_id}")
            continue
        values = chunk.model_dump(exclude={"metadata"})
        values["source_type"] = chunk.source_type.value
        for key in ("section_title", "word_count", "char_count", "chunking_version"):
            values[key] = chunk.metadata.get(key)
        chunk_rows.append({**values, "details": chunk.metadata})
    chunks_hash = manifest["corpus_fingerprint"]
    docs_hash = manifest["files"]["documents.jsonl"]
    artifact_hash = file_hash(embeddings / "manifest.json")
    return {
        db.sources: list(sources.values()),
        db.documents: document_rows,
        db.chunks: chunk_rows,
        db.corpus_releases: [
            {
                "id": release_id,
                "manifest_hash": file_hash(root / "manifest.json"),
                "fingerprint": fingerprint([doc.model_dump(mode="json") for doc in documents]),
                "chunk_file_hash": chunks_hash,
                "raw_file_hash": docs_hash,
                "cleaned_file_hash": docs_hash,
                "document_count": len(documents),
                "chunk_count": len(chunks),
                "details": manifest,
                "chunk_fingerprint": fingerprint(
                    [chunk.model_dump(mode="json") for chunk in chunks]
                ),
            }
        ],
        db.corpus_release_documents: [
            {"release_id": release_id, "document_id": doc.document_id, "ordinal": i}
            for i, doc in enumerate(documents)
        ],
        db.corpus_release_chunks: [
            {"release_id": release_id, "chunk_id": chunk.chunk_id, "ordinal": i}
            for i, chunk in enumerate(chunks)
        ],
        db.embedding_artifacts: [
            {
                "id": artifact_hash,
                "corpus_release_id": release_id,
                "model_name": artifact["model"],
                "model_revision": artifact["revision"],
                "dimension": artifact["dimension"],
                "dtype": artifact["dtype"],
                "normalized": artifact["normalized"],
                "chunk_count": len(chunks),
                "chunk_file_hash": chunks_hash,
                "vectors_file_hash": artifact["files"]["vectors.npy"],
                "metadata_file_hash": artifact["files"]["metadata.jsonl"],
                "manifest_file_hash": artifact_hash,
                "artifact_location": embeddings.as_posix(),
                "details": artifact,
            }
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", required=True, type=Path)
    parser.add_argument("--embeddings", required=True, type=Path)
    parser.add_argument("--release-id", required=True)
    parser.add_argument("--config", type=Path, default=Path("configs/retrieval.yaml"))
    args = parser.parse_args()
    with session_factory().begin() as session:
        prepared = prepare(
            session,
            args.snapshot,
            args.embeddings,
            load_retrieval_config(args.config).dense,
            args.release_id,
        )
        result = import_snapshot(session, prepared)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
