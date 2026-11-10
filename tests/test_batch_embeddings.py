import json

import numpy as np
import pytest

from trustmed.retrieval.batch_embeddings import file_hash, load_embeddings, write_embeddings


def make_chunks(path):
    rows = [
        dict(
            chunk_id=f"c{i}",
            document_id=f"d{i}",
            text=str(i + 1),
            source_name="MedlinePlus",
            source_type="authoritative_medical",
            chunk_index=0,
            retrieved_at="2026-11-09T00:00:00Z",
        )
        for i in range(3)
    ]
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def fake(texts):
    return [[float(text), 1] for text in texts]


def test_batch_round_trip_and_fingerprint(tmp_path):
    path = tmp_path / "chunks.jsonl"
    make_chunks(path)
    output = tmp_path / "vectors"
    expected = write_embeddings(path, output, fake, model="mock", revision="fixed", batch_size=2)
    matrix, rows, manifest = load_embeddings(output)
    assert manifest == expected
    assert manifest["chunks_sha256"] == file_hash(path)
    assert matrix.shape == (3, 2)
    assert [r["chunk_id"] for r in rows] == ["c0", "c1", "c2"]
    assert [r["document_id"] for r in rows] == ["d0", "d1", "d2"]
    expected_matrix = np.asarray(fake(["1", "2", "3"]))
    np.testing.assert_allclose(
        matrix, expected_matrix / np.linalg.norm(expected_matrix, axis=1, keepdims=True)
    )
    second = write_embeddings(
        path, tmp_path / "second", fake, model="mock", revision="fixed", batch_size=1
    )
    assert second["files"] == manifest["files"]
    with (output / "metadata.jsonl").open("a", encoding="utf-8") as handle:
        handle.write("\n")
    with pytest.raises(ValueError, match="hash mismatch"):
        load_embeddings(output)


@pytest.mark.parametrize("vector", [[float("nan"), 2], [float("inf"), 2], [0, 0], []])
def test_invalid_vectors_are_not_published(tmp_path, vector):
    path = tmp_path / "chunks.jsonl"
    make_chunks(path)
    output = tmp_path / "vectors"
    with pytest.raises(ValueError):
        write_embeddings(
            path,
            output,
            lambda texts: [vector for _ in texts],
            model="mock",
            revision="fixed",
            batch_size=2,
        )
    assert not output.exists()


def test_empty_and_bad_shape(tmp_path):
    path = tmp_path / "chunks.jsonl"
    path.touch()
    output = tmp_path / "vectors"
    with pytest.raises(ValueError, match="Empty"):
        write_embeddings(path, output, fake, model="mock", revision="fixed")
    make_chunks(path)
    with pytest.raises(ValueError, match="shape"):
        write_embeddings(path, output, lambda texts: [[1, 2]], model="mock", revision="fixed")
    assert not output.exists()
