import json
from pathlib import Path

import pytest
import requests

from trustmed.ingestion.corpus import (
    CorpusConfig,
    Entry,
    ingest_corpus,
    load_manifest,
    parse_record,
)

SET_ID = "d5e07a0c-7e14-4756-9152-9fea485d654a"


def entry(source, **values):
    return Entry(
        source=source,
        method="spl_xml" if source == "dailymed" else "html",
        domain="drug" if source == "dailymed" else "clinical",
        topics=["diabetes"],
        **values,
    )


def test_config_allowlist():
    assert len(load_manifest(Path(__file__).parents[1] / "configs/corpus.yaml").entries) == 14
    with pytest.raises(ValueError):
        entry("cdc", url="https://www.cdc.gov@other.example/page")
    with pytest.raises(ValueError):
        entry("dailymed", set_id="not-a-uuid")


def test_spl_extracts_label_and_version():
    record = entry("dailymed", set_id=SET_ID)
    xml = f"""<document xmlns="urn:hl7-org:v3"><setId root="{SET_ID}"/>
    <title>Example Label</title><versionNumber value="7"/><component><structuredBody>
    <component><section><title>Warnings</title><text><paragraph>Keep warning text.</paragraph>
    </text></section></component></structuredBody></component></document>"""
    doc = parse_record(record, xml)
    assert doc.metadata["spl_version"] == "7"
    assert SET_ID in doc.url and doc.source_name == "DailyMed"
    assert "Warnings" in doc.raw_text and "Keep warning text." in doc.raw_text
    with pytest.raises(ValueError, match="SET ID mismatch"):
        parse_record(record, xml.replace(SET_ID, "ac018f64-fd9d-4b3c-b0ac-ca305b8df635"))


def test_manifest_failure_isolation_and_duplicate_provenance():
    entries = [
        entry("medlineplus", url="https://medlineplus.gov/topic.html"),
        entry("cdc", url="https://www.cdc.gov/a/"),
        entry("cdc", url="https://www.cdc.gov/a"),
        entry("cdc", url="https://www.cdc.gov/unavailable"),
        entry("cdc", url="https://www.cdc.gov/other"),
        entry("cdc", url="https://www.cdc.gov/disabled", enabled=False),
    ]
    calls = []

    def mock_fetch(session, record, timeout):
        calls.append(record.url)
        if record.url.endswith("unavailable"):
            raise requests.Timeout("offline fixture")
        body = "Other article" if record.url.endswith("other") else "Same  article"
        return f"<h1>Fixture</h1><main><p>{body}</p></main>".encode()

    docs, ledger = ingest_corpus(CorpusConfig(entries=entries, delay=0), fetcher=mock_fetch)
    assert [r["status"] for r in ledger] == [
        "included",
        "duplicate",
        "duplicate",
        "failed",
        "included",
        "disabled",
    ]
    assert len(calls) == 4 and len(docs) == 2
    assert ledger[1]["document_id"] == ledger[2]["document_id"] != docs[0].document_id
    assert ledger[1]["duplicate_of"] == docs[0].document_id
    assert ledger[1]["source_name"] == "CDC"
    assert docs[1].metadata["topics"] == ["diabetes"]
    assert json.loads(json.dumps(ledger)) == ledger
