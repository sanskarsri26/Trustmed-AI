"""Write a batched vector matrix and an aligned chunk provenance sidecar."""

import hashlib
import json
import platform
import tempfile
from datetime import datetime, timezone
from itertools import islice
from pathlib import Path

import numpy as np

from trustmed.schemas import Chunk


def file_hash(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def chunks_from(path):
    with Path(path).open("rb") as handle:
        for number, line in enumerate(handle, 1):
            if line.strip():
                try:
                    yield Chunk.model_validate_json(line)
                except ValueError as exc:
                    raise ValueError(f"Invalid chunk on line {number}") from exc


def write_embeddings(
    chunks,
    output,
    encode,
    *,
    model,
    revision,
    batch_size=16,
    device="cpu",
    normalize=True,
    software=None,
):
    """Encode in input order. Publish artifacts only after a complete successful run."""
    if batch_size < 1 or not model or not revision:
        raise ValueError("Positive batch size and model/revision are required")
    output = Path(output)
    if output.exists():
        raise FileExistsError(f"Choose a fresh output directory: {output}")
    fingerprint = file_hash(chunks)
    ids = set()
    for chunk in chunks_from(chunks):
        if chunk.chunk_id in ids:
            raise ValueError(f"Duplicate chunk ID: {chunk.chunk_id}")
        ids.add(chunk.chunk_id)
    count = len(ids)
    del ids
    if count == 0:
        raise ValueError("Empty chunk input")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".embedding-", dir=output.parent) as temp:
        stage = Path(temp) / "artifacts"
        stage.mkdir()
        matrix = None
        offset = 0
        records = chunks_from(chunks)
        try:
            with (stage / "metadata.jsonl").open("w", encoding="utf-8") as handle:
                while batch := list(islice(records, batch_size)):
                    vectors = np.asarray(encode([c.text for c in batch]), dtype=np.float32)
                    if (
                        vectors.ndim != 2
                        or vectors.shape[0] != len(batch)
                        or not vectors.shape[1]
                        or not np.isfinite(vectors).all()
                    ):
                        raise ValueError("Invalid embedding shape or non-finite values")
                    norms = np.linalg.norm(vectors.astype(np.float64), axis=1)
                    if (norms == 0).any():
                        raise ValueError("Zero embedding vector")
                    if normalize:
                        vectors = (vectors / norms[:, None]).astype(np.float32)
                    if matrix is None:
                        matrix = np.lib.format.open_memmap(
                            stage / "vectors.npy",
                            mode="w+",
                            dtype=np.float32,
                            shape=(count, vectors.shape[1]),
                        )
                    if vectors.shape[1] != matrix.shape[1] or offset + len(batch) > count:
                        raise ValueError("Embedding dimensions or chunk count changed")
                    matrix[offset : offset + len(batch)] = vectors
                    for row, chunk in enumerate(batch, offset):
                        metadata = {
                            "row": row,
                            "chunk_id": chunk.chunk_id,
                            "document_id": chunk.document_id,
                            "model": model,
                            "revision": revision,
                            "normalized": normalize,
                        }
                        handle.write(json.dumps(metadata) + "\n")
                    offset += len(batch)
            if matrix is None or offset != count or file_hash(chunks) != fingerprint:
                raise ValueError("Chunk input changed while embedding")
            dimension = matrix.shape[1]
            matrix.flush()
        finally:
            records.close()
            del matrix
        manifest = {
            "model": model,
            "revision": revision,
            "normalized": normalize,
            "device": device,
            "batch_size": batch_size,
            "rows": count,
            "dimension": dimension,
            "dtype": "float32",
            "chunks_sha256": fingerprint,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "software": {
                "python": platform.python_version(),
                "numpy": np.__version__,
                **(software or {}),
            },
            "files": {name: file_hash(stage / name) for name in ("vectors.npy", "metadata.jsonl")},
        }
        (stage / "manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )
        stage.rename(output)
    return manifest


def load_embeddings(output):
    """Verify hashes, metadata and finite vectors before returning a read-only matrix."""
    root = Path(output)
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    for name in ("vectors.npy", "metadata.jsonl"):
        if file_hash(root / name) != manifest["files"][name]:
            raise ValueError(f"Artifact hash mismatch: {name}")
    rows = [
        json.loads(line)
        for line in (root / "metadata.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    vectors = np.load(root / "vectors.npy", mmap_mode="r", allow_pickle=False)
    if (
        vectors.shape != (manifest["rows"], manifest["dimension"])
        or len(rows) != len(vectors)
        or vectors.dtype != np.float32
        or len({row["chunk_id"] for row in rows}) != len(rows)
        or any(row["row"] != i for i, row in enumerate(rows))
    ):
        raise ValueError("Vector and metadata alignment mismatch")
    for start in range(0, len(vectors), 1024):
        if not np.isfinite(vectors[start : start + 1024]).all():
            raise ValueError("Non-finite stored vectors")
    return vectors, rows, manifest


def validate_corpus_embeddings(chunks, chunk_file_hash, output, *, model, revision, normalize):
    """Bind saved rows to an already verified corpus snapshot and encoder settings."""
    if not revision:
        raise ValueError("Saved embeddings require a pinned model revision")
    vectors, rows, manifest = load_embeddings(output)
    expected = {"model": model, "revision": revision, "normalized": normalize}
    for name, value in expected.items():
        if manifest.get(name) != value:
            raise ValueError(f"Saved embedding {name} does not match retrieval configuration")
    if chunk_file_hash != manifest["chunks_sha256"]:
        raise ValueError("Saved embeddings do not match the chunk-file SHA-256")
    if not chunks or len(chunks) != len(rows):
        raise ValueError("Saved embeddings and corpus row counts differ")
    for chunk, row in zip(chunks, rows, strict=True):
        if (row["chunk_id"], row["document_id"]) != (chunk.chunk_id, chunk.document_id):
            raise ValueError("Saved embedding row does not match corpus chunk/document ID")
        if any(row.get(name) != value for name, value in expected.items()):
            raise ValueError("Saved embedding row encoder metadata differs from manifest")
    return vectors, manifest


def load_corpus_embeddings(chunks_path, output, *, model, revision, normalize):
    """Read the exact file bytes and use the shared saved-vector validator."""
    digest = file_hash(chunks_path)
    chunks = list(chunks_from(chunks_path))
    vectors, manifest = validate_corpus_embeddings(
        chunks,
        digest,
        output,
        model=model,
        revision=revision,
        normalize=normalize,
    )
    if file_hash(chunks_path) != digest:
        raise ValueError("Chunk input changed during validation")
    return chunks, vectors, manifest
