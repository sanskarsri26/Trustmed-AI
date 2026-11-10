from pathlib import Path

import pytest

from trustmed.jsonl import read_jsonl, write_jsonl
from trustmed.preprocessing.chunking import chunk_document, detect_sections, normalize, sentences
from trustmed.retrieval.config import ChunkingConfig, load_retrieval_config
from trustmed.schemas import Chunk

FIXTURES = Path(__file__).parent / "fixtures"


def test_short_lab_kept_whole(make_document):
    doc = make_document((FIXTURES / "lab.txt").read_text())
    chunks = chunk_document(doc)
    assert len(chunks) == 1
    assert chunks[0].text == normalize(doc.raw_text)
    assert "5.7" in chunks[0].text and "6.5" in chunks[0].text


def test_long_drug_determinism_size_coverage_and_provenance(make_document):
    doc = make_document((FIXTURES / "drug.txt").read_text())
    chunks = chunk_document(doc)
    assert len(chunks) > 2
    assert chunks == chunk_document(doc)
    assert len({c.chunk_id for c in chunks}) == len(chunks)
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))
    assert all(c.text and c.metadata["word_count"] <= 300 for c in chunks)
    assert any(c.metadata["section_title"] == "IMPORTANT WARNING:" for c in chunks)
    assert any(
        c.metadata["section_title"] == "What side effects can this medication cause?"
        for c in chunks
    )
    for section in detect_sections(doc.raw_text):
        for sentence in sentences(section.body):
            assert any(sentence in c.text for c in chunks)
    for chunk in chunks:
        for key in [
            "document_id",
            "source_name",
            "source_type",
            "title",
            "url",
            "retrieved_at",
            "published_at",
        ]:
            assert getattr(chunk, key) == getattr(doc, key)
        assert chunk.evidence_kind == "reference"
        assert chunk.metadata["original_document_content_hash"] == doc.content_hash
        assert chunk.metadata["char_count"] == len(chunk.text)
        assert chunk.metadata["word_count"] == len(chunk.text.split())
    chunks[0].metadata["custom"]["value"] = 2
    assert doc.metadata["custom"]["value"] == 1


def test_sentence_overlap_and_no_cross_section_overlap(make_document):
    text = " ".join(f"Sentence {i} has exactly seven words here." for i in range(15))
    config = ChunkingConfig(target_words=30, max_words=45, min_words=10, overlap_words=10)
    chunks = chunk_document(make_document(text), config)
    assert len(chunks) > 1
    for first, second in zip(chunks, chunks[1:]):
        assert sentences(first.text)[-1] in second.text
    assert all(c.text.endswith(".") for c in chunks)
    text = "Symptoms " + text + " Treatment " + text.replace("Sentence", "Treatment")
    chunks = chunk_document(make_document(text), config)
    treatment = next(c for c in chunks if c.metadata["section_title"] == "Treatment")
    assert "Sentence" not in treatment.text


def test_small_tail_merges_without_exceeding_max(make_document):
    text = " ".join(f"Sentence {i} has exactly seven words here." for i in range(7))
    config = ChunkingConfig(target_words=40, max_words=50, min_words=15, overlap_words=0)
    chunks = chunk_document(make_document(text), config)
    assert len(chunks) == 1  # 49 words is below the maximum even if above target.
    text += " One more sentence here."
    chunks = chunk_document(make_document(text), config)
    assert len(chunks) == 2
    assert all(15 <= c.metadata["word_count"] <= 50 for c in chunks)


def test_long_indivisible_sentence_allowed_and_marked(make_document):
    text = " ".join(["qualifier"] * 350) + "."
    chunks = chunk_document(make_document(text))
    assert len(chunks) == 1
    assert chunks[0].text == text
    assert chunks[0].metadata["oversized_sentence"] is True


def test_headings_for_disease_and_general_title_lines():
    text = (FIXTURES / "disease.txt").read_text()
    assert len(detect_sections(text)) == 3
    assert detect_sections("Monitoring Plan\nRepeated measurements are useful.")[0].title == (
        "Monitoring Plan"
    )
    assert len(detect_sections("Plain prose without section headings.")) == 1
    assert sentences("Dr. Example measured A1C 6.5 today. Another sentence.") == [
        "Dr. Example measured A1C 6.5 today.",
        "Another sentence.",
    ]


def test_config_validation_and_disabled_sections(make_document):
    for kwargs in [{"max_words": 10}, {"overlap_words": 220}, {"min_words": 0}]:
        with pytest.raises(ValueError):
            ChunkingConfig(**kwargs)
    assert load_retrieval_config("configs/retrieval.yaml").chunking.max_words == 300
    doc = make_document((FIXTURES / "drug.txt").read_text())
    chunks = chunk_document(doc, ChunkingConfig(preserve_sections=False))
    assert all(c.metadata["word_count"] <= 300 for c in chunks)


def test_jsonl_and_invalid_line(tmp_path, make_document):
    chunks = chunk_document(make_document("Some laboratory text."))
    path = tmp_path / "chunks.jsonl"
    assert write_jsonl(chunks, path) == 1
    assert list(read_jsonl(path, Chunk)) == chunks
    path.write_text("\ninvalid json\n")
    with pytest.raises(ValueError, match="line 2"):
        list(read_jsonl(path, Chunk))


def test_inline_warning_reference_is_not_a_section():
    sections = detect_sections(
        "What special precautions should I follow? "
        "Follow instructions in the IMPORTANT WARNING section. "
        "What other information should I know? Keep a medication list."
    )
    assert [s.title for s in sections] == [
        "What special precautions should I follow?",
        "What other information should I know?",
    ]


def test_chunking_and_retrieval_clis(tmp_path, make_document):
    import os
    import subprocess
    import sys

    from trustmed.evaluation.retrieval_metrics import RetrievalQuestion

    source = tmp_path / "documents.jsonl"
    output = tmp_path / "chunks.jsonl"
    questions = tmp_path / "questions.jsonl"
    write_jsonl([make_document("A1C → glucose 6.5 percentage.", "A1C")], source)
    write_jsonl(
        [
            RetrievalQuestion(
                id="q1", question="A1C 6.5", relevant_document_titles=["A1C"], domain="lab"
            )
        ],
        questions,
    )
    environment = {**os.environ, "PYTHONIOENCODING": "ascii"}

    def run(script, *args):
        result = subprocess.run(
            [sys.executable, f"scripts/{script}.py", *map(str, args)],
            capture_output=True,
            text=True,
            env=environment,
        )
        assert result.returncode == 0, result.stderr
        return result.stdout

    assert "Documents processed: 1" in run("chunk_documents", "--input", source, "--output", output)
    assert "Indexed chunks: 1" in run("build_bm25", "--chunks", output)
    assert "title=A1C" in run("search_bm25", "--chunks", output, "--query", "A1C", "--top-k", 1)
    assert "MRR: 1.0000" in run("evaluate_bm25", "--chunks", output, "--questions", questions)
