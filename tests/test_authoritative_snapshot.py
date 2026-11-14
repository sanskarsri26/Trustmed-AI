import json

import numpy as np
import pytest

from trustmed.ingestion.corpus import CorpusConfig
from trustmed.ingestion.snapshot import build_snapshot, discover, validate_snapshot
from trustmed.jsonl import read_jsonl
from trustmed.retrieval.batch_embeddings import (
    chunks_from,
    load_corpus_embeddings,
    write_embeddings,
)
from trustmed.retrieval.config import ChunkingConfig
from trustmed.schemas import Document


def test_snapshot_discovery_refresh_and_embedding_reuse(tmp_path):
    config = CorpusConfig(
        delay=0,
        entries=[
            {
                "source": "medlineplus",
                "method": "html",
                "url": f"https://medlineplus.gov/{slug}.html",
                "domain": "clinical",
                "topics": ["diabetes"],
            }
            for slug in ("c", "b", "a", "a")
        ],
    )
    assert [entry.url.rsplit("/", 1)[-1] for entry in discover(config, 2)] == [
        "a.html",
        "b.html",
    ]
    texts = {
        "a.html": "Alpha diabetes topic.",
        "b.html": "Beta diabetes topic.",
        "c.html": "Alpha diabetes topic.",
    }
    fetched = []

    def fetcher(session, entry, timeout):
        slug = entry.url.rsplit("/", 1)[-1]
        fetched.append(slug)
        if slug not in texts:
            raise ValueError("HTTP 410")
        return f'<h1>{slug}</h1><main id="topic-summary">{texts[slug]}</main>'

    initial = tmp_path / "initial"
    build_snapshot(config, ChunkingConfig(), 2, initial, fetcher=fetcher)
    assert fetched == ["a.html", "b.html"]
    documents = list(read_jsonl(initial / "documents.jsonl", Document))
    previous_chunks = initial / "chunks.jsonl"
    repeat = tmp_path / "repeat"
    build_snapshot(config, ChunkingConfig(), 3, repeat, documents, fetcher=fetcher)
    repeat_manifest = validate_snapshot(repeat)
    assert repeat_manifest["documents"] == 2
    assert repeat_manifest["corpus_fingerprint"] == validate_snapshot(initial)["corpus_fingerprint"]
    assert set(repeat_manifest["changes"].values()) == {"UNCHANGED"}

    texts["b.html"] = "Modified diabetes topic."
    current = tmp_path / "current"
    build_snapshot(config, ChunkingConfig(), 3, current, documents, fetcher=fetcher)
    assert set(validate_snapshot(current)["changes"].values()) == {"MODIFIED", "UNCHANGED"}

    def encode(batch):
        return np.array([[len(item), 1] for item in batch])

    original = tmp_path / "original-vectors"
    updated = tmp_path / "updated-vectors"
    settings = {"model": "model", "revision": "revision"}
    write_embeddings(previous_chunks, original, encode, **settings)
    old_chunks, old_vectors, _ = load_corpus_embeddings(
        previous_chunks, original, normalize=True, **settings
    )
    reuse = {
        c.chunk_id: ((c.document_id, c.text), vector)
        for c, vector in zip(old_chunks, old_vectors, strict=True)
    }
    new_file = current / "chunks.jsonl"
    result = write_embeddings(new_file, updated, encode, **settings, reuse=reuse, dimension=2)
    assert result["incremental"] == {"reused": 1, "computed": 1, "removed": 1}
    new_chunks, new_vectors, _ = load_corpus_embeddings(
        new_file, updated, normalize=True, **settings
    )
    for chunk, vector in zip(new_chunks, new_vectors, strict=True):
        if chunk.chunk_id in reuse:
            np.testing.assert_array_equal(vector, reuse[chunk.chunk_id][1])
    assert {c.chunk_id for c in chunks_from(new_file)} == {c.chunk_id for c in new_chunks}
    with pytest.raises(ValueError, match="revision"):
        load_corpus_embeddings(new_file, updated, model="model", revision="wrong", normalize=True)
    with pytest.raises(ValueError, match="SHA-256"):
        load_corpus_embeddings(previous_chunks, updated, normalize=True, **settings)
    manifest_path = current / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["chunks"] = 0
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="disagrees"):
        validate_snapshot(current)

    del texts["b.html"]
    removal = tmp_path / "removal"
    manifest = build_snapshot(config, ChunkingConfig(), 3, removal, documents, fetcher=fetcher)
    assert manifest["documents"] == 1
    assert manifest["changes"]["https://medlineplus.gov/b.html"] == "REMOVED"
