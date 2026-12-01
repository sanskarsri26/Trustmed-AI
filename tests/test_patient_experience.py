from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pytest
from pydantic import ValidationError

from trustmed.ingestion.experience import (
    DiscussionPage,
    ExperienceImportConfig,
    normalize_experiences,
)
from trustmed.jsonl import write_jsonl
from trustmed.knowledge_graph.build import build_records
from trustmed.orchestration.finalization import finalize
from trustmed.orchestration.grounding import GenerationError, QwenGrounding
from trustmed.orchestration.medication_scope import drug_aliases
from trustmed.orchestration.pipeline import build_pipeline
from trustmed.retrieval.batch_embeddings import write_embeddings
from trustmed.retrieval.config import RetrievalConfig, load_retrieval_config
from trustmed.retrieval.experience import PatientExperienceRetriever, requests_experiences
from trustmed.schemas.grounding import (
    ExperienceDraft,
    ExperienceObservation,
    GroundingEvidence,
    GroundingRequest,
)
from trustmed.terminology.curated import CuratedTerminology
from trustmed.verification.grounded import verify_draft

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def snapshot():
    page = DiscussionPage(
        source="Synthetic fixture",
        url="https://example.test/discussion/diabetes?tracking=1",
        html=(ROOT / "tests/fixtures/experience_discussion.html").read_text(encoding="utf-8"),
        retrieved_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    result = normalize_experiences([page])
    assert result == normalize_experiences([page])
    return result


def test_ingestion_minimizes_and_deduplicates(snapshot):
    documents, chunks, counts = snapshot
    assert (len(documents), len(chunks)) == (2, 2)
    assert counts == dict(pages=1, duplicates=1, redactions=1, skipped_pages=0)
    assert documents[1].published_at is None
    assert "example.test" not in documents[0].raw_text
    assert "Copied quote" not in documents[1].raw_text
    assert chunks[0].url == "https://example.test/discussion/diabetes"
    assert chunks[0].source_type == "patient_experience"
    assert not build_records(chunks, [])["claims"]


def test_bounds_and_malformed():
    page = DiscussionPage(
        source="Synthetic fixture",
        url="https://example.test/discussion/diabetes",
        html="<h1>Incomplete",
        retrieved_at=datetime.now(UTC),
    )
    _, chunks, counts = normalize_experiences([page] * 4, ExperienceImportConfig(max_pages=1))
    assert not chunks and counts["pages"] == counts["skipped_pages"] == 1
    with pytest.raises(ValidationError):
        ExperienceImportConfig(rate_delay_seconds=0)


class Encoder:
    def encode_document(self, texts, **kwargs):
        return np.ones((len(texts), 2))

    encode_query = encode_document


def test_isolated_retrieval_and_fusion(snapshot):
    _, chunks, _ = snapshot
    config = RetrievalConfig()
    lexical = PatientExperienceRetriever(chunks * 2, config)
    assert len(lexical.bm25.chunks) == 2
    assert lexical.search("blood glucose")[0].evidence_id == "P1"
    hybrid = PatientExperienceRetriever(chunks, config, dense=True, encoder=Encoder())
    ranked = hybrid.search("blood glucose")
    assert set(ranked[0].passage.metadata["retrieval_methods"]) == {"bm25", "dense"}
    with pytest.raises(ValidationError):
        GroundingEvidence(evidence_id="E1", passage=ranked[0].passage, rank=1)
    with pytest.raises(ValueError):
        PatientExperienceRetriever(
            [chunks[0].model_copy(update={"source_type": "authoritative_medical"})], config
        )


def test_saved_experience_matrix_requires_matching_canonical_snapshot(snapshot, tmp_path):
    _, chunks, _ = snapshot
    config = load_retrieval_config(ROOT / "configs/retrieval.yaml")
    path, output = tmp_path / "chunks.jsonl", tmp_path / "matrix"
    write_jsonl(chunks, path)
    encoder = Encoder()
    write_embeddings(
        path,
        output,
        encoder.encode_document,
        model=config.dense.model_name,
        revision=config.dense.revision,
    )
    saved = PatientExperienceRetriever(chunks, config, encoder=encoder, artifacts=(path, output))
    assert saved.search("blood glucose")[0].evidence_id == "P1"
    with pytest.raises(ValueError, match="differs from PostgreSQL"):
        PatientExperienceRetriever(chunks[:1], config, artifacts=(path, output))


@pytest.mark.parametrize(
    ("query", "wanted", "comparing", "expected"),
    [
        ("metformin", {"Metformin"}, False, {0}),
        ("metformin glipizide combination", {"Metformin", "Glipizide"}, False, {2}),
        ("metformin versus glipizide", {"Metformin", "Glipizide"}, True, {0, 1}),
    ],
)
def test_experience_scope_before_fusion(snapshot, query, wanted, comparing, expected):
    terminology = CuratedTerminology(ROOT / "configs/terminology_demo.yaml")
    texts = [
        "One writer reported taking metformin.",
        "One writer reported taking glipizide.",
        "One writer reported taking a metformin and glipizide combination tablet.",
        "One writer mentioned metformin and glipizide in different years.",
    ]
    chunks = [
        snapshot[1][0].model_copy(update={"chunk_id": f"fixture-{index}", "text": text})
        for index, text in enumerate(texts)
    ]
    retriever = PatientExperienceRetriever(chunks, RetrievalConfig(), dense=True, encoder=Encoder())
    rows = retriever.search(query, product_scope=(wanted, drug_aliases(terminology), comparing))
    assert {row.passage.passage_text for row in rows} == {texts[index] for index in expected}
    assert all(row.evidence_id.startswith("P") for row in rows)


def test_policy_run_skip_and_optional_failure(snapshot):
    terminology = CuratedTerminology(ROOT / "configs/terminology_demo.yaml")
    clinical = Mock()
    clinical.search.return_value = []
    experience = Mock()
    experience.search.return_value = PatientExperienceRetriever(
        snapshot[1], RetrievalConfig()
    ).search("blood glucose")
    pipeline = build_pipeline(terminology, {"bm25": clinical}, experience_retriever=experience)
    result = pipeline.invoke({"user_query": "What is A1C?", "mode": "bm25"})
    assert result["experience_query_reason"] == "query_not_experiential"
    experience.search.assert_not_called()
    args = {"user_query": "What is it like managing type 2 diabetes?", "mode": "bm25"}
    assert pipeline.invoke(args)["patient_experience_evidence"]
    experience.search.return_value = []
    empty = pipeline.invoke(args)
    assert empty["experience_query_reason"] == "experience_requested"
    assert not empty["patient_experience_evidence"]
    experience.search.side_effect = RuntimeError()
    assert pipeline.invoke(args)["experience_query_reason"] == "unavailable"


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("What do patients say about metformin?", True),
        ("What have people experienced with metformin?", True),
        ("How do people feel after starting metformin?", True),
        ("What do users report about metformin?", True),
        ("What are people's experiences with metformin?", True),
        ("What do reviews say about metformin?", True),
        ("Are there any firsthand accounts of taking metformin?", True),
        ("What have others noticed while taking metformin?", True),
        ("What side effects do people report experiencing?", True),
        ("How do patients describe living with type 2 diabetes?", True),
        ("What are metformin's documented side effects, and what have patients reported?", True),
        (
            "What does clinical evidence say about metformin, "
            "and how do patients describe taking it?",
            True,
        ),
        ("Are patient reports consistent with the clinical evidence?", True),
        ("What is metformin used for?", False),
        ("What are the clinically established side effects of metformin?", False),
        ("How is type 2 diabetes diagnosed?", False),
        ("What does A1C measure?", False),
        ("What are the clinical recommendations for day-to-day diabetes management?", False),
        ("Can patient experiences establish whether metformin is safe?", False),
        ("Do patient reports prove that metformin causes kidney damage?", False),
    ],
)
def test_experience_policy_natural_variants_and_clinical_controls(query, expected):
    assert requests_experiences(query) is expected


def test_scope_filters_both_rankings_before_selecting_p_citations(snapshot):
    retriever = PatientExperienceRetriever(
        snapshot[1], RetrievalConfig(), dense=True, encoder=Encoder()
    )
    assert retriever.search("diabetes management")
    assert not retriever.search(
        "What have people experienced with metformin?", scope=("metformin",)
    )
    hits = retriever.search("What do people say about diabetes?", scope=("type 2 diabetes",))
    assert hits and all("type 2 diabetes" in item.passage.passage_text.lower() for item in hits)
    assert hits[0].evidence_id == "P1"


@pytest.mark.parametrize(
    "observation",
    [
        "The individual tracks blood glucose levels daily and keeps notes near their breakfast "
        "plate for management purposes.",
        "They kept blood glucose notes near their breakfast plate every morning.",
        "They frequently kept blood glucose notes by their breakfast plate.",
        "They kept blood glucose notes near their breakfast plate for several months.",
        "They checked their blood glucose 3 times and kept notes by their plate.",
    ],
)
def test_note_taking_fixture_does_not_support_frequency_or_duration(snapshot, observation):
    [note] = PatientExperienceRetriever(snapshot[1], RetrievalConfig()).search(
        "blood glucose", top_k=1
    )
    assert "For day-to-day type 2 diabetes management" in note.passage.passage_text
    generator = QwenGrounding()
    generator._complete = Mock()
    assert generator.verify_experience(observation, note).state == "UNSUPPORTED"
    generator._complete.assert_not_called()


def test_explicit_frequency_accepts_paraphrase_only_when_excerpt_supports_it(snapshot):
    [note] = PatientExperienceRetriever(snapshot[1], RetrievalConfig()).search(
        "blood glucose", top_k=1
    )
    text = "I tracked my blood glucose every day. I kept my notes beside my breakfast plate."
    note = note.model_copy(
        update={"passage": note.passage.model_copy(update={"passage_text": text})}
    )
    generator = QwenGrounding()
    observation = "The person monitored their blood glucose daily."
    generator._complete = Mock(
        side_effect=lambda instructions, data, schema, **options: schema(
            state="SUPPORTED", rationale="Fixture", supporting_quote=text.split(". ")[0]
        )
    )
    assert generator.verify_experience(observation, note).state == "SUPPORTED"
    generator._complete.side_effect = lambda instructions, data, schema, **options: schema(
        state="SUPPORTED", rationale="Fixture", supporting_quote=text.split(". ")[1]
    )
    assert generator.verify_experience(observation, note).state == "UNSUPPORTED"


def test_browser_experience_search_uses_bm25_when_artifacts_are_unreadable(
    snapshot, tmp_path, monkeypatch, caplog
):
    from sqlalchemy.exc import SQLAlchemyError

    from scripts import serve_voyager_chat

    chat = serve_voyager_chat.VoyagerChat.__new__(serve_voyager_chat.VoyagerChat)
    chat.config = RetrievalConfig()
    chat.sessions = Mock()
    chat.sessions.return_value = Mock(__enter__=Mock(), __exit__=Mock(return_value=False))
    chat.experience_artifacts = (tmp_path / "chunks.jsonl", tmp_path / "missing")
    repo = Mock()
    repo.return_value.list_chunks.return_value = snapshot[1]
    monkeypatch.setattr(serve_voyager_chat, "ExperienceRepository", repo)
    assert chat.search("blood glucose")[0].evidence_id == "P1"
    assert "status=dense_unavailable fallback=bm25" in caplog.text

    repo.return_value.list_chunks.side_effect = SQLAlchemyError()
    with pytest.raises(RuntimeError, match="Experience storage unavailable"):
        chat.search("blood glucose")


def test_publication_keeps_anecdotes_out_of_clinical_scoring(snapshot):
    evidence = PatientExperienceRetriever(snapshot[1], RetrievalConfig()).search("blood glucose")
    request = GroundingRequest(
        request_id="test",
        query="What do patients say?",
        as_of=datetime.now(UTC).date(),
        entities=[],
        intents=[],
        specialist_statuses={},
        evidence=[],
        patient_experience_evidence=evidence,
        experience_query_reason="experience_requested",
        evidence_profile={},
        limitations=[],
    )
    generator = Mock()
    generator.metadata = {}
    generator.summarize_experiences.return_value = {
        "observations": [
            {"text": "Most patients keep notes.", "evidence_id": "P1"},
            {"text": "The writer kept blood glucose notes by their plate.", "evidence_id": "P1"},
        ]
    }
    generator.verify_experience.return_value.state = "SUPPORTED"
    answer = finalize(request, generator, Mock(), Mock())
    generator.generate.assert_not_called()
    assert answer.trust_score.factual_claim_count == 0
    assert not answer.citations
    assert answer.patient_experience_citations[0].evidence_id == "P1"
    assert "anecdotal" in answer.answer_text and "Most patients" not in answer.answer_text
    assert "Synthetic engineering fixture (fictional)" in answer.answer_text

    from trustmed.schemas.grounding import GroundedDraft

    draft = GroundedDraft.model_validate(
        {
            "answer": "A claim",
            "limitations": [],
            "claims": [{"claim_id": "G1", "text": "Metformin lowers A1C.", "evidence_ids": ["P1"]}],
        }
    )
    verifier = Mock()
    assert verify_draft(request, draft, verifier, Mock(), "fixture")[0].state == "INSUFFICIENT"
    verifier.assert_not_called()
    with pytest.raises(ValidationError):
        ExperienceObservation(text="An observation", evidence_id="E1")


def test_experience_verifier_failure_preserves_other_verified_observation(snapshot):
    retriever = PatientExperienceRetriever(snapshot[1], RetrievalConfig())
    evidence = retriever.search("blood glucose walked lunch")
    request = GroundingRequest(
        request_id="partial-experience",
        query="What do people say about living with diabetes?",
        as_of=datetime.now(UTC).date(),
        entities=[],
        intents=[],
        specialist_statuses={},
        evidence=[],
        patient_experience_evidence=evidence,
        experience_query_reason="experience_requested",
        evidence_profile={},
        limitations=[],
    )
    generator = Mock(metadata={})
    generator.summarize_experiences.return_value = {
        "observations": [
            {"text": "One person described a daily routine.", "evidence_id": "P1"},
            {"text": "One person described a different routine.", "evidence_id": "P2"},
        ]
    }
    generator.verify_experience.side_effect = [
        GenerationError("Malformed output"),
        Mock(state="SUPPORTED"),
    ]
    answer = finalize(request, generator, Mock(), Mock())
    assert [row.evidence_id for row in answer.patient_experience_citations] == ["P2"]
    assert answer.trust_score.factual_claim_count == 0


@pytest.mark.parametrize(
    ("added_detail", "quote"),
    [
        ("while on metformin", "I kept my blood glucose notes beside my breakfast plate."),
        ("because metformin improved glucose levels", "Metformin improved glucose levels."),
        ("for six months", "I kept my blood glucose notes for six months."),
        ("and their blood glucose improved", "My blood glucose improved."),
        ("and walked with a friend after lunch", "I walked with a friend after lunch."),
        ("", "I kept my blood glucose notes beside my breakfast plate."),
    ],
)
def test_experience_verification_is_bound_to_the_cited_passage(snapshot, added_detail, quote):
    retriever = PatientExperienceRetriever(snapshot[1], RetrievalConfig())
    note = retriever.search("blood glucose")[0].model_copy(update={"evidence_id": "P2"})
    walk = retriever.search("walked friend")[0].model_copy(update={"evidence_id": "P1"})
    request = GroundingRequest(
        request_id="source-specific",
        query="What do patients say about managing diabetes?",
        as_of=datetime.now(UTC).date(),
        entities=["Metformin"],
        intents=[],
        specialist_statuses={},
        evidence=[],
        patient_experience_evidence=[walk, note],
        experience_query_reason="experience_requested",
        evidence_profile={},
        limitations=[],
    )
    generator = QwenGrounding()
    observation = f"The writer kept blood glucose notes near their breakfast plate {added_detail}."

    def complete(instructions, data, schema, *, max_tokens):
        if schema is ExperienceDraft:
            return schema(observations=[ExperienceObservation(text=observation, evidence_id="P2")])
        assert data["patient_experience"]["evidence_id"] == "P2"
        assert "walked with a friend" not in data["patient_experience"]["passage"]
        return schema(
            state="SUPPORTED", rationale="Simulate a permissive model.", supporting_quote=quote
        )

    generator._complete = Mock(side_effect=complete)
    answer = finalize(request, generator, Mock(), Mock())
    if added_detail:
        assert not answer.patient_experience_citations
        assert "No relevant supported anecdotes" in answer.answer_text
    else:
        assert [row.evidence_id for row in answer.patient_experience_citations] == ["P2"]
        assert "Synthetic engineering fixture (fictional)" in answer.answer_text
    assert answer.trust_score.factual_claim_count == 0
    medication_request = request.model_copy(
        update={
            "query": (
                "What is metformin used for, and what do patients say "
                "about taking metformin every day?"
            )
        }
    )
    assert not finalize(medication_request, generator, Mock(), Mock()).patient_experiences
