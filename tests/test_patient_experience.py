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
from trustmed.orchestration.pipeline import build_pipeline
from trustmed.retrieval.batch_embeddings import write_embeddings
from trustmed.retrieval.config import RetrievalConfig, load_retrieval_config
from trustmed.retrieval.experience import PatientExperienceRetriever
from trustmed.schemas.grounding import ExperienceObservation, GroundingEvidence, GroundingRequest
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
    experience.search.side_effect = RuntimeError()
    assert pipeline.invoke(args)["experience_query_reason"] == "unavailable"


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
