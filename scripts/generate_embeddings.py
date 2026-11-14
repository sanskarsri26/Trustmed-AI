"""Generate a versioned embedding matrix from Chunk JSONL."""

import argparse
import json
from importlib.metadata import version
from pathlib import Path

import yaml

from trustmed.retrieval.batch_embeddings import (
    chunks_from,
    load_corpus_embeddings,
    load_embeddings,
    write_embeddings,
)

BASE_MODEL = "sentence-transformers/multi-qa-mpnet-base-cos-v1"
BASE_REVISION = "d51b22a1dfa8184e9258074e56e2875e50612dca"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chunks", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--config", type=Path, default=Path("configs/retrieval.yaml"))
    parser.add_argument("--model")
    parser.add_argument("--revision")
    parser.add_argument("--batch-size", type=int)
    parser.add_argument("--device", choices=("cpu", "cuda", "auto"))
    parser.add_argument("--previous-chunks", type=Path)
    parser.add_argument("--previous-embeddings", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    settings = (yaml.safe_load(args.config.read_text(encoding="utf-8")) or {}).get("dense", {})
    model = args.model or settings.get("model_name", BASE_MODEL)
    revision = args.revision or (settings.get("revision") if not args.model else None)
    revision = revision or (BASE_REVISION if model == BASE_MODEL else None)
    batch_size = args.batch_size if args.batch_size is not None else settings.get("batch_size", 16)
    if not revision or batch_size < 1 or (args.output.exists() and not args.dry_run):
        parser.error("Use a pinned revision, positive batch size, and fresh output directory")
    if next(chunks_from(args.chunks), None) is None:
        parser.error("Empty chunk input")
    device = args.device or settings.get("device", "cpu")
    normalize = settings.get("normalize_embeddings", True)
    if bool(args.previous_chunks) != bool(args.previous_embeddings):
        parser.error("Supply both previous chunks and previous embeddings")
    reuse = None
    if args.previous_chunks:
        if (model, revision, normalize) != (BASE_MODEL, BASE_REVISION, True):
            parser.error("Incremental reuse requires the pinned normalized authoritative encoder")
        previous, vectors, prior_manifest = load_corpus_embeddings(
            args.previous_chunks,
            args.previous_embeddings,
            model=model,
            revision=revision,
            normalize=normalize,
        )
        if prior_manifest["dimension"] != 768:
            parser.error("Incremental reuse requires 768-dimensional vectors")
        reuse = {
            chunk.chunk_id: ((chunk.document_id, chunk.text), vector)
            for chunk, vector in zip(previous, vectors, strict=True)
        }
    if args.dry_run:
        current = {}
        for chunk in chunks_from(args.chunks):
            if chunk.chunk_id in current:
                parser.error(f"Duplicate chunk ID: {chunk.chunk_id}")
            current[chunk.chunk_id] = (chunk.document_id, chunk.text)
        cached = reuse or {}
        matched = sum(
            chunk_id in cached and cached[chunk_id][0] == identity
            for chunk_id, identity in current.items()
        )
        print(
            json.dumps(
                {
                    "reused": matched,
                    "computed": len(current) - matched,
                    "removed": len(cached.keys() - current.keys()),
                }
            )
        )
        return
    from sentence_transformers import SentenceTransformer

    encoder = SentenceTransformer(
        model,
        revision=revision,
        device=None if device == "auto" else device,
        cache_folder=settings.get("cache_dir"),
        trust_remote_code=False,
    )

    def encode(texts):
        return encoder.encode_document(
            texts, batch_size=batch_size, show_progress_bar=False, convert_to_numpy=True
        )

    manifest = write_embeddings(
        args.chunks,
        args.output,
        encode,
        model=model,
        revision=revision,
        batch_size=batch_size,
        device=str(encoder.device),
        normalize=normalize,
        reuse=reuse,
        dimension=768 if model == BASE_MODEL and revision == BASE_REVISION else None,
        software={p: version(p) for p in ("torch", "sentence-transformers", "transformers")},
    )
    vectors, rows, _ = load_embeddings(args.output)
    for chunk, row in zip(chunks_from(args.chunks), rows, strict=True):
        if (chunk.chunk_id, chunk.document_id) != (row["chunk_id"], row["document_id"]):
            raise ValueError("Stored metadata does not match input chunks")
    print(json.dumps(manifest, indent=2))
    print(f"Verified readable vectors and chunk metadata: {vectors.shape}")


if __name__ == "__main__":
    main()
