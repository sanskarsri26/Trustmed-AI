import hashlib
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
import requests

from trustmed.config import MedlinePlusConfig, load_sources
from trustmed.ingestion.base import write_jsonl
from trustmed.ingestion.medlineplus import content_hash, ingest, normalize_whitespace, parse_html
from trustmed.schemas import Document

FIXTURES = Path(__file__).parent / "fixtures"
URL = "https://medlineplus.gov/diabetes.html"


def test_topic_extraction_and_provenance():
    doc = parse_html((FIXTURES / "topic.html").read_text(), URL)
    assert doc.title == "Diabetes"
    assert doc.raw_text == "Diabetes affects blood glucose. Talk to your clinician."
    assert doc.url == URL
    assert doc.source_name == "MedlinePlus"
    assert doc.source_type == "authoritative_medical"
    assert doc.retrieved_at.utcoffset().total_seconds() == 0
    assert doc.published_at is None
    assert doc.content_hash == hashlib.sha256(doc.raw_text.encode()).hexdigest()
    assert parse_html((FIXTURES / "topic.html").read_text(), URL).document_id == doc.document_id


def test_whitespace_hash():
    assert normalize_whitespace(" a\n b\t c ") == "a b c"
    assert content_hash(" a  b ") == content_hash("a b")


@pytest.mark.parametrize(
    "html", ["", "<html>no article</html>", (FIXTURES / "empty.html").read_text()]
)
def test_empty(html):
    assert parse_html(html, URL) is None


def test_malformed_and_title_fallback():
    doc = parse_html((FIXTURES / "malformed.html").read_text(), URL)
    assert doc.raw_text == "Unclosed paragraph"
    assert doc.title is None
    assert parse_html("<title>Fallback</title><main>Text</main>", URL).title == "Fallback"


def test_jsonl(tmp_path):
    doc = parse_html("<main>Text</main>", URL)
    output = tmp_path / "nested" / "documents.jsonl"
    assert write_jsonl([doc, doc], output) == 2
    assert [Document.model_validate_json(line) for line in output.read_text().splitlines()] == [
        doc,
        doc,
    ]


@patch("trustmed.ingestion.medlineplus.requests.Session")
def test_batch_continues_after_failures(session_class, caplog):
    session = session_class.return_value.__enter__.return_value
    ok = MagicMock(status_code=200, text="<main>Text</main>")
    empty = MagicMock(status_code=200, text="<main></main>")
    redirect = MagicMock(status_code=302)
    http_error = MagicMock()
    http_error.raise_for_status.side_effect = requests.HTTPError("404")
    session.get.side_effect = [requests.Timeout("timeout"), http_error, empty, redirect, ok]
    config = MedlinePlusConfig(urls=[URL] * 5, delay=0, timeout=4)
    docs = list(ingest(config))
    assert len(docs) == 1
    assert docs[0].metadata["http_status"] == 200
    assert session.get.call_count == 5
    session.get.assert_called_with(URL, timeout=4, allow_redirects=False)
    assert "User-Agent" in session.headers.update.call_args.args[0]
    assert "Skipping empty" in caplog.text
    assert "Failed to fetch" in caplog.text


@patch("trustmed.ingestion.medlineplus.requests.Session")
def test_disabled_and_limit(session_class):
    assert list(ingest(MedlinePlusConfig(enabled=False, urls=[URL]))) == []
    session_class.assert_not_called()
    session = session_class.return_value.__enter__.return_value
    session.get.return_value = MagicMock(status_code=200, text="<article>Text</article>")
    assert len(list(ingest(MedlinePlusConfig(urls=[URL] * 2), limit=1))) == 1
    assert session.get.call_count == 1


def test_config(tmp_path):
    path = tmp_path / "sources.yaml"
    path.write_text("sources:\n  medlineplus:\n    urls: []\n")
    assert load_sources(path).urls == []
    for kwargs in [{"timeout": 0}, {"delay": -1}, {"urls": ["https://example.com"]}]:
        with pytest.raises(ValueError):
            MedlinePlusConfig(**kwargs)


def test_cli_empty_config_and_invalid_timeout(tmp_path):
    import subprocess
    import sys

    config = tmp_path / "sources.yaml"
    config.write_text("sources:\n  medlineplus:\n    urls: []\n")
    output = tmp_path / "output.jsonl"
    command = [
        sys.executable,
        "scripts/ingest_medlineplus.py",
        "--config",
        str(config),
        "--output",
        str(output),
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert not output.exists()
    result = subprocess.run(command + ["--timeout", "0"], capture_output=True, text=True)
    assert result.returncode == 2
    assert "greater than 0" in result.stderr
