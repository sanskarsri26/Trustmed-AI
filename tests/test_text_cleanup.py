import hashlib
import subprocess
import sys

import pytest

from trustmed.jsonl import read_jsonl, write_jsonl
from trustmed.preprocessing.chunking import chunk_document
from trustmed.preprocessing.text_cleanup import clean_document, repair_mojibake
from trustmed.retrieval.config import CleanupConfig
from trustmed.schemas import Document


@pytest.mark.parametrize("symbol", ["\u00ae", "\u2013", "\u2014", "\u2019", "\u2264", "\u00b0"])
def test_recognized_mojibake_and_clean_unicode(symbol):
    damaged = symbol.encode("utf-8").decode("latin1")
    assert repair_mojibake(damaged) == symbol
    assert repair_mojibake(symbol) == symbol
    try:
        damaged = symbol.encode("utf-8").decode("cp1252")
    except UnicodeDecodeError:
        return
    assert repair_mojibake(damaged) == symbol


def test_clean_preserves_meaning_identity_and_hashes(make_document):
    text = (
        "Take Metformin 500 mg twice daily with meals; do not double a missed dose. "
        "A1C 5.7% to 6.5%; pressure 130/80 mm Hg; glucose 126 mg/dL. "
        "IMPORTANT WARNING: Call your doctor if symptoms develop. "
        "Glucophage\u00c2\u00ae 1\u00e2\u0080\u00932 weeks."
    )
    doc = make_document(text, "Metformin")
    result = clean_document(doc)
    assert "Glucophage\u00ae 1\u20132 weeks." in result.raw_text
    assert result.raw_text.startswith(text[: text.index("Glucophage")])
    for key in [
        "document_id",
        "source_name",
        "source_type",
        "url",
        "title",
        "retrieved_at",
        "published_at",
    ]:
        assert getattr(result, key) == getattr(doc, key)
    assert result.metadata["cleanup"]["original_content_hash"] == doc.content_hash
    assert result.content_hash == hashlib.sha256(result.raw_text.encode()).hexdigest()
    assert result.content_hash != doc.content_hash
    assert doc.raw_text == text
    assert clean_document(doc) == result
    assert clean_document(result) == result  # Includes stable traceability metadata.
    for chunk in chunk_document(result):
        assert chunk.metadata["original_document_content_hash"] == doc.content_hash
        assert chunk.metadata["parent_document_content_hash"] == result.content_hash
        assert chunk.metadata["cleanup"]["cleaned_content_hash"] == result.content_hash
    result.metadata["custom"]["value"] = 9
    assert doc.metadata["custom"]["value"] == 1


def test_clean_text_and_disabled_cleanup_unchanged(make_document):
    text = "Use 5 mg daily. A1C 6.5% and temperature 37\u00b0C. Do not stop treatment."
    doc = make_document(text)
    assert clean_document(doc).raw_text == text
    assert clean_document(doc).content_hash == doc.content_hash
    assert clean_document(doc, CleanupConfig(enabled=False)) == doc
    assert (
        clean_document(make_document("  Line one.\n\nLine   two. ")).raw_text
        == "Line one. Line two."
    )


def test_navigation_and_duplicate_menu_require_strong_evidence(make_document):
    headings = [
        "Why is this medication prescribed?",
        "How should this medicine be used?",
        "What special precautions should I follow?",
        "What other information should I know?",
    ]
    menu = " ".join(headings)
    body = "IMPORTANT WARNING: Keep this warning. " + " ".join(
        h + " Clinical content." for h in headings
    )
    prefix = (
        "You Are Here: Home → Drugs → Metformin URL of this page: "
        "https://medlineplus.gov/druginfo/meds/example.html "
        "Metformin pronounced as (met for' min) "
    )
    doc = make_document(prefix + menu + " " + body, "Metformin")
    cleaned = clean_document(doc)
    assert cleaned.raw_text == body
    assert "IMPORTANT WARNING:" in cleaned.raw_text
    assert clean_document(make_document(menu + " Actual instructions.")).raw_text == (
        menu + " Actual instructions."
    )
    unrelated = doc.model_copy(update={"url": "https://example.org/article"})
    assert clean_document(unrelated).raw_text == unrelated.raw_text
    assert clean_document(
        make_document("Clinical wording: URL of this page: is a quoted label.")
    ).raw_text == ("Clinical wording: URL of this page: is a quoted label.")


def test_cleanup_cli_and_raw_file_protection(tmp_path, make_document):
    source = tmp_path / "raw.jsonl"
    output = tmp_path / "clean.jsonl"
    write_jsonl([make_document("  A1C   6.5% test. ")], source)
    before = source.read_bytes()
    command = [sys.executable, "scripts/clean_documents.py", "--input", str(source)]
    result = subprocess.run(command + ["--output", str(output)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert list(read_jsonl(output, Document))[0].raw_text == "A1C 6.5% test."
    assert source.read_bytes() == before
    result = subprocess.run(command + ["--output", str(source)], capture_output=True, text=True)
    assert result.returncode == 2
    assert source.read_bytes() == before
