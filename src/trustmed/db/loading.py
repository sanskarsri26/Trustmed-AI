"""Storage adapter for the existing retrieval algorithms."""

import json
from pathlib import Path

from trustmed.evaluation.benchmark_agent import fingerprint
from trustmed.retrieval.batch_embeddings import file_hash
from trustmed.retrieval.dense import DenseRetriever


def load_verified_chunks(repository, release_id):
    release = repository.get_corpus_release(release_id)
    if release is None:
        raise ValueError(f"Unknown corpus release: {release_id}")
    chunks = repository.list_chunks(release_id)
    if (
        len(chunks) != release["chunk_count"]
        or fingerprint([c.model_dump(mode="json") for c in chunks]) != release["chunk_fingerprint"]
    ):
        raise ValueError("Database chunk snapshot differs from registered fingerprint")
    return chunks, release


def load_saved_dense(
    repository, release_id, artifact_id, config, *, artifact_dir=None, encoder=None
):
    chunks, release = load_verified_chunks(repository, release_id)
    registration = repository.get_embedding_artifact(release_id, artifact_id)
    if registration is None:
        raise ValueError("No such registered artifact for this corpus release")
    path = Path(artifact_dir or registration["artifact_location"])
    if (
        file_hash(path / "manifest.json") != registration["manifest_file_hash"]
        or registration["chunk_file_hash"] != release["chunk_file_hash"]
    ):
        raise ValueError("Artifact manifest or corpus SHA-256 differs from registration")
    manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
    expected = {
        "model_name": manifest["model"],
        "model_revision": manifest["revision"],
        "normalized": manifest["normalized"],
        "dimension": manifest["dimension"],
        "dtype": manifest["dtype"],
        "chunk_count": manifest["rows"],
        "chunk_file_hash": manifest["chunks_sha256"],
        "vectors_file_hash": manifest["files"]["vectors.npy"],
        "metadata_file_hash": manifest["files"]["metadata.jsonl"],
    }
    if any(registration[key] != value for key, value in expected.items()):
        raise ValueError("Artifact manifest differs from registered encoder or file metadata")
    return DenseRetriever.from_corpus_artifacts(
        chunks,
        release["chunk_file_hash"],
        path,
        config,
        encoder=encoder,
    )
