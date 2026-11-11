from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import requests

from trustmed.knowledge_graph.build import build_records
from trustmed.terminology.extraction import extract
from trustmed.terminology.normalization import Terminology

CONFIG = Path(__file__).resolve().parents[1] / "configs/entities.yaml"


def chunk(text):
    return SimpleNamespace(chunk_id="chunk", document_id="doc", text=text)


def test_extraction_offsets_and_overlap():
    source = chunk("A1C, type 2 diabetes and metformin. A1C again.")
    rows = list(extract([source, chunk("")], CONFIG))
    assert sorted(m.text for m in rows) == ["A1C", "A1C", "metformin", "type 2 diabetes"]
    assert len({m.mention_id for m in rows}) == 4
    assert rows == list(extract([source], CONFIG))
    for row in rows:
        assert row.document_id == "doc"
        assert source.text[row.start_char : row.end_char] == row.text


def test_unknown_chemical_keeps_label():
    nlp = Mock()
    nlp.meta = {"version": "test"}
    nlp.pipe.return_value = [
        SimpleNamespace(ents=[SimpleNamespace(start_char=0, end_char=7, label_="CHEMICAL")])
    ]
    (row,) = extract([chunk("lithium")], CONFIG, nlp)
    assert row.text == "lithium"
    assert row.raw_label == "CHEMICAL"
    assert row.mapped_entity_type is None


@pytest.mark.parametrize(("size", "status"), [(0, "UNRESOLVED"), (1, "MATCHED"), (2, "AMBIGUOUS")])
def test_rx_status_and_cache(tmp_path, size, status):
    terminology = Terminology(tmp_path)
    terminology.request = Mock(return_value={"version": "example", "apiVersion": "example"})
    terminology.rx = Mock(return_value=[{"id": str(i), "name": str(i)} for i in range(size)])
    (row,) = extract([chunk("metformin")], CONFIG)
    actual = terminology.normalize(row)
    assert actual["status"] == status
    assert actual["api_version"] == "example"
    assert actual == terminology.normalize(row)
    terminology.rx.assert_called_once_with("metformin")
    terminology.request.assert_called_once()


def test_umls_filter_and_snomed(tmp_path):
    client = Terminology(tmp_path, key="fixture", umls_release="2025AB")
    client.request = Mock(
        side_effect=[
            {"result": {"results": [{"ui": "C0000000"}]}},
            {"result": {"name": "Fixture", "semanticTypes": [{"name": "Laboratory Procedure"}]}},
            {"result": [{"rootSource": "SNOMEDCT_US", "code": "https://example.test/123"}]},
        ]
    )
    (lab,) = extract([chunk("A1C")], CONFIG)
    result = client.normalize(lab)
    assert result["status"] == "MATCHED"
    assert result["candidates"][0]["snomedct_us"] == ["123"]
    assert client.request.call_args_list[0].args[1]["semanticTypes"] == "T059|T060"


def test_request_timeout_is_bounded(tmp_path, monkeypatch):
    monkeypatch.setattr("trustmed.terminology.normalization.time.sleep", Mock())
    client = Terminology(tmp_path)
    client.session.get = Mock(side_effect=requests.Timeout)
    with pytest.raises(RuntimeError, match="three attempts"):
        client.request("https://example.test")
    assert client.session.get.call_count == 3
    assert client.session.get.call_args.kwargs["timeout"] == 10


@pytest.mark.parametrize(
    ("sentence", "expected"),
    [
        ("Metformin is used to treat type 2 diabetes.", 1),
        ("Metformin is used to treat type 2 diabetes (condition in which insulin is involved).", 1),
        ("Metformin is used to treat type 2 diabetes (except in some cases).", 0),
        ("Metformin and type 2 diabetes are discussed in this article.", 0),
        ("Metformin is not used to treat type 2 diabetes.", 0),
    ],
)
def test_relations_require_explicit_affirmative_evidence(sentence, expected):
    source = chunk(sentence)
    rows = list(extract([source], CONFIG))
    client = Mock()
    client.normalize.side_effect = lambda m: {
        "status": "MATCHED",
        "system": "RxNorm" if m.text == "Metformin" else "UMLS",
        "release": "fixture",
        "normalizer": "1",
        "method": "exact",
        "api_version": None,
        "candidates": [{"id": m.text, "name": m.text}],
    }
    records = build_records([source], rows, client)
    assert len(records["claims"]) == expected
    for claim in records["claims"]:
        assert claim["relationship"] == "USED_FOR"
        assert claim["chunk_id"] == "chunk"
        assert claim["sentence"] == source.text[claim["start_char"] : claim["end_char"]]
    assert records == build_records([source], rows, client)


def test_projection_binds_parameters():
    pytest.importorskip("sqlalchemy")
    from trustmed.knowledge_graph.neo4j_projection import project

    tx = Mock()
    name = "x') MATCH (n) DETACH DELETE n"
    entities = [{"entity_id": "stable", "entity_type": "LaboratoryTest", "canonical_name": name}]
    project(tx, entities, [], [])
    calls = tx.run.call_args_list
    assert all("MERGE" in call.args[0] and name not in call.args[0] for call in calls)
    assert any(call.kwargs["rows"] == entities for call in calls)


def test_umls_disease_ambiguity(tmp_path):
    client = Terminology(tmp_path, key="fixture", umls_release="2025AB")
    client.request = Mock(
        side_effect=[
            {"result": {"results": [{"ui": "C0000001"}, {"ui": "C0000002"}]}},
            {"result": {"name": "Fixture condition A", "semanticTypes": [{"name": "Disease"}]}},
            {"result": {"name": "Fixture condition B", "semanticTypes": [{"name": "Disease"}]}},
        ]
    )
    (mention,) = extract([chunk("type 2 diabetes")], CONFIG)
    result = client.normalize(mention)
    assert result["status"] == "AMBIGUOUS"
    assert len(result["candidates"]) == 2
    assert result["release"] == "2025AB"


def test_requests_respect_configured_spacing(tmp_path, monkeypatch):
    sleep = Mock()
    monkeypatch.setattr("trustmed.terminology.normalization.time.sleep", sleep)
    monkeypatch.setattr("trustmed.terminology.normalization.time.monotonic", lambda: 100)
    client = Terminology(tmp_path, rps=2)
    client.session.get = Mock(return_value=Mock(status_code=200))
    client.request("https://example.test")
    client.request("https://example.test")
    assert [call.args[0] for call in sleep.call_args_list] == [0, 0.5]
