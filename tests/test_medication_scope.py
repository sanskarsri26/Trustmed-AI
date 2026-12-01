from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from test_conversation_memory import TERMS
from test_grounded_pipeline import check, claim, draft, evidence, request, supported

from trustmed.orchestration.finalization import finalize
from trustmed.orchestration.medication_scope import applicable, drug_aliases, requested_products
from trustmed.orchestration.memory import MemoryRetriever
from trustmed.orchestration.pipeline import build_pipeline
from trustmed.orchestration.understanding import understand
from trustmed.retrieval.experience import asks_about_anecdotal_causation, requests_experiences
from trustmed.schemas import RetrievalResult
from trustmed.schemas.entity import EntityType
from trustmed.schemas.grounding import ExperienceEvidence
from trustmed.verification.grounded import verify_draft

QUESTIONS = [
    "What is type 2 diabetes?",
    "What are its common symptoms?",
    "How is this condition usually treated?",
    "What is metformin used for?",
    "What are its common side effects?",
    "What do patients report about taking it?",
    "What are the clinically documented side effects, and how do patient experiences compare?",
    "Do these patient experiences prove that metformin causes those side effects?",
]


def test_eight_turn_focus_routing_and_switch():
    memory = MemoryRetriever(Mock(), TERMS)
    context = {}
    for idx, prompt in enumerate(QUESTIONS):
        q, resolution = memory.resolve(prompt, context)
        understood = understand(q, TERMS)
        topic = "Diabetes Mellitus, Type 2" if idx < 3 else "Metformin"
        assert [e.canonical_name for e in understood.resolved_entities] == [topic]
        assert requests_experiences(q) == (idx in (5, 6))
        context.update(memory.extract(prompt, understood, resolution))
        assert context["ACTIVE_TOPIC"] == [topic] and not context["AMBIGUOUS_TOPIC"]
    switch = "What are the side effects of Lantus?"
    context.update(memory.extract(switch, understand(switch, TERMS), "EXPLICIT"))
    q, status = memory.resolve(QUESTIONS[6], context)
    assert status == "MEMORY" and "Insulin glargine" in q


@pytest.mark.parametrize(
    ("product", "title", "expected"),
    [
        ("metformin", "Glipizide and Metformin HCl Tablets, USP", False),
        ("metformin", "LANTUS (insulin glargine)", False),
        ("metformin", "Metformin", True),
        ("glipizide/metformin combination tablets", "Metformin", False),
        (
            "glipizide/metformin combination tablets",
            "Glipizide and Metformin HCl Tablets, USP",
            True,
        ),
        ("Lantus", "LANTUS (insulin glargine)", True),
    ],
)
def test_product_identity_for_adverse_effects(product, title, expected):
    q = f"What are the side effects of {product}?"
    p = evidence().passage.model_copy(update={"title": title})
    assert (
        applicable(p, q, requested_products(q, understand(q, TERMS)), drug_aliases(TERMS))
        is expected
    )


def test_wrong_product_with_passage_support_is_unpublishable():
    ctx = request(evidence(text="Lantus can cause this reaction."))
    ctx.entities = ["Metformin"]
    ctx.medication_aliases = drug_aliases(TERMS)
    rows = verify_draft(
        ctx, draft(claim("Lantus can cause this reaction.")), supported, check, "fixture"
    )
    assert rows[0].state == "INSUFFICIENT" and not rows[0].verified_evidence_ids
    # Rewording a combination-product citation as a monotherapy claim also fails.
    ctx.evidence[0].passage.title = "Glipizide and Metformin HCl Tablets, USP"
    rows = verify_draft(
        ctx, draft(claim("Metformin can cause this reaction.")), supported, check, "fixture"
    )
    assert not rows[0].verified_evidence_ids and rows[0].state != "SUPPORTED"


def test_causal_proof_abstains_without_relevant_clinical_evidence():
    ctx = request()
    ctx.query = QUESTIONS[-1]
    result = finalize(ctx, Mock(metadata={}), supported, check)
    assert result.answer_text.startswith("No. Individual patient reports alone cannot establish")
    assert result.trust_score_v2.overall_score is None and not result.patient_experiences
    assert not applicable(evidence().passage, ctx.query, {"Metformin"}, drug_aliases(TERMS))
    assert applicable(
        evidence(text="Spontaneous reports alone cannot establish causality.").passage,
        ctx.query,
        {"Metformin"},
        drug_aliases(TERMS),
    )


def test_eight_turn_graph_checks_product_before_fusion_and_publication():
    store, retriever, experiences = Mock(), Mock(), Mock()
    context = {}
    store.load.side_effect = lambda key: ([], context.copy())
    store.save_turn.side_effect = lambda key, query, answer, changes: context.update(changes)
    experiences.search.return_value = []
    rows = []
    for i, title in enumerate(
        ["Lantus", "Glipizide and Metformin HCl Tablets, USP", "Metformin"], 1
    ):
        passage = evidence(f"E{i}").passage.model_copy(update={"title": title})
        rows.append(
            RetrievalResult(
                query="fixture",
                chunk_id=passage.chunk_id,
                rank=i,
                score=1 / i,
                retriever="fixture",
                evidence=passage,
            )
        )
    retriever.search.return_value = rows
    generator = Mock(metadata={})
    generator.generate.return_value = draft(claim("Lantus has a fixture reaction."))
    generator.assess_answer_relevance.return_value = "ANSWER_RELEVANT"
    graph = build_pipeline(
        TERMS,
        dict.fromkeys(("bm25", "dense", "graph"), retriever),
        conversation_store=store,
        experience_retriever=experiences,
        generator=generator,
        verifier=supported,
        provenance=check,
    )
    for turn, query in enumerate(QUESTIONS, 1):
        result = graph.invoke({"user_query": query, "conversation_id": "fixture", "mode": "fused"})
        if turn in (5, 7):
            assert result["retrieval_trace"] == dict.fromkeys(("bm25", "dense", "graph"), 3)
            assert [r.evidence.title for r in result["final_results"]] == ["Metformin"]
            assert [r.passage.title for r in result["grounding_request"].evidence] == ["Metformin"]
            assert not result["grounded_answer"]["verified_claims"]
        if turn == 8:
            assert result["final_response"].startswith("No. Individual patient reports")
            assert result["grounded_answer"]["trust_score_v2"]["overall_score"] is None
    assert store.save_turn.call_count == 8
    assert experiences.search.call_count == 2


@pytest.fixture
def alternate_terminology():
    # Isolate the behavior from both the bundled vocabulary and the retrieval corpus.
    names = {
        "Amlodipine": ("amlodipine", "norvasc"),
        "Benazepril": ("benazepril", "lotensin"),
        "Losartan": ("losartan", "cozaar"),
    }
    return SimpleNamespace(
        release="audit-fixture",
        excluded=set(),
        concepts={
            (EntityType.TREATMENT_OR_INTERVENTION, alias): ("fixture", {"id": name, "name": name})
            for name, aliases in names.items()
            for alias in aliases
        },
    )


@pytest.mark.parametrize(
    ("question", "title", "accepted"),
    [
        ("Which adverse reactions are associated with Norvasc?", "Amlodipine", True),
        ("What adverse effects can losartan cause?", "Cozaar tablets", True),
        ("What are the adverse reactions to Cozaar?", "Amlodipine", False),
        ("What are the adverse reactions to Norvasc?", "Amlodipine and benazepril", False),
        pytest.param(
            "What are the adverse reactions to Norvasc?",
            "Amlodipine and Unlisteddrug fixed-dose tablets",
            False,
        ),
        ("What are the side effects of amlodipine/benazepril?", "Amlodipine", False),
        ("What are the side effects of amlodipine/benazepril?", "Amlodipine and benazepril", True),
        pytest.param(
            "What adverse effects can amlodipine cause?",
            "Lotrel (amlodipine and benazepril)",
            False,
            id="both-ingredients-visible",
        ),
        pytest.param(
            "Compare side effects of amlodipine versus benazepril",
            "Amlodipine and benazepril fixed-dose capsules",
            False,
        ),
    ],
)
def test_alternate_product_title_filter(alternate_terminology, question, title, accepted):
    allowed = requested_products(question, understand(question, alternate_terminology))
    passage = evidence().passage.model_copy(update={"title": title})
    assert applicable(passage, question, allowed, drug_aliases(alternate_terminology)) is accepted


@pytest.mark.parametrize("title", [None, "Adverse reactions and precautions"])
def test_clear_passage_scope_without_product_title(alternate_terminology, title):
    question = "What are the adverse effects of Cozaar?"
    passage = evidence(text="Losartan tablets: adverse reactions include dizziness.").passage
    passage.title = title
    wanted = requested_products(question, understand(question, alternate_terminology))
    assert applicable(passage, question, wanted, drug_aliases(alternate_terminology))


@pytest.mark.parametrize(
    ("followup", "expected"),
    [
        ("What are its side effects?", "MEMORY"),
        ("What are the documented side effects, and how do patient reports compare?", "MEMORY"),
        ("What adverse reactions does this medication have?", "MEMORY"),
        ("Can you explain photosynthesis?", "INDEPENDENT"),
        pytest.param(
            "How do reported patient experiences compare with its documented adverse reactions?",
            "MEMORY",
            id="explicit-pronoun-reversed-comparison",
        ),
        pytest.param(
            "How do documented adverse reactions compare with patient reports?",
            "MEMORY",
        ),
        pytest.param(
            "Switch to a new drug called Exampledrug. What are its side effects?",
            "EXPLICIT",
        ),
    ],
)
def test_paraphrases_after_one_turn(alternate_terminology, followup, expected):
    memory = MemoryRetriever(Mock(), alternate_terminology)
    question = "Tell me about Norvasc."
    context = memory.extract(question, understand(question, alternate_terminology), "EXPLICIT")
    resolved, status = memory.resolve(followup, context)
    assert status == expected
    if expected == "MEMORY":
        assert "Amlodipine" in resolved


@pytest.mark.parametrize(
    ("switch", "expected_entities", "status"),
    [
        ("Now tell me about Cozaar.", ["Losartan"], "MEMORY"),
        ("Compare Norvasc versus Lotensin.", ["Amlodipine", "Benazepril"], "AMBIGUOUS_REFERENCE"),
        pytest.param(
            "Tell me about the amlodipine/benazepril combination.",
            ["Amlodipine", "Benazepril"],
            "MEMORY",
        ),
    ],
)
def test_alternate_medication_switch_and_reference(
    alternate_terminology, switch, expected_entities, status
):
    memory = MemoryRetriever(Mock(), alternate_terminology)
    context = memory.extract(switch, understand(switch, alternate_terminology), "EXPLICIT")
    assert sorted(context["ACTIVE_TOPIC"]) == sorted(expected_entities)
    resolved, actual = memory.resolve("What are its common side effects?", context)
    assert actual == status
    if status == "MEMORY":
        assert all(name in resolved for name in expected_entities)


@pytest.mark.parametrize(
    ("statement", "published"),
    [
        ("Cozaar has a fixture adverse reaction.", True),
        ("Norvasc has a fixture adverse reaction.", False),
        ("Losartan and benazepril have a fixture adverse reaction.", False),
        pytest.param(
            "Unlisteddrug has a fixture adverse reaction.",
            False,
        ),
    ],
)
def test_alternate_claim_verification_scope(alternate_terminology, statement, published):
    passage = evidence(text=statement)
    passage.passage.title = "Losartan"
    ctx = request(passage)
    ctx.query = "What adverse reactions does Cozaar cause?"
    ctx.entities = ["Losartan"]
    ctx.medication_aliases = drug_aliases(alternate_terminology)
    judgment = verify_draft(ctx, draft(claim(statement)), supported, check, "fixture")[0]
    assert (judgment.state == "SUPPORTED") is published


@pytest.mark.parametrize(
    ("query", "proof", "experiential"),
    [
        ("Can these patient reports establish that Cozaar caused the reaction?", True, False),
        ("Do those anecdotes prove that Norvasc caused it?", True, False),
        ("How do people describe taking Norvasc?", False, True),
        ("How do patient experiences compare with documented effects of Cozaar?", False, True),
        ("Can Cozaar cause adverse effects?", False, False),
        pytest.param(
            "Do patient experiences show that Cozaar caused it?",
            True,
            False,
        ),
        pytest.param(
            "Is causation established by these patient experiences?",
            True,
            False,
        ),
        pytest.param(
            "Do patient reports prove useful for investigating possible causes?",
            False,
            True,
        ),
    ],
)
def test_causation_and_experience_paraphrases(query, proof, experiential):
    assert (asks_about_anecdotal_causation(query), requests_experiences(query)) == (
        proof,
        experiential,
    )


@pytest.mark.parametrize(
    ("product", "suffix", "applies"),
    [
        ("Lantus", "d5e07a0c-7e14-4756-9152-9fea485d654a", True),
        ("Glipizide/Metformin", "ac018f64-fd9d-4b3c-b0ac-ca305b8df635", True),
        ("Metformin", "ac018f64-fd9d-4b3c-b0ac-ca305b8df635", False),
        ("Metformin", "a696005.html", True),
    ],
)
def test_curated_canonical_product_provenance(product, suffix, applies):
    url = next(url for url in TERMS.medication_products if url.endswith(suffix))
    passage = evidence().passage.model_copy(update={"url": url, "title": "Adverse reactions"})
    query = f"What adverse reactions are documented for {product}?"
    wanted = requested_products(query, understand(query, TERMS))
    assert (
        applicable(passage, query, wanted, drug_aliases(TERMS), TERMS.medication_products)
        is applies
    )


@pytest.mark.parametrize(
    ("new_drug", "expected_focus"),
    [("Cozaar", ["Losartan"]), ("Exampledrug", [])],
)
def test_switch_with_both_old_and_new_names(alternate_terminology, new_drug, expected_focus):
    memory = MemoryRetriever(Mock(), alternate_terminology)
    q = f"Switch from Norvasc to {new_drug}. What are its side effects?"
    resolved, status = memory.resolve(q, {})
    context = memory.extract(q, understand(resolved, alternate_terminology), status)
    assert status == "EXPLICIT"
    assert context["ACTIVE_TOPIC"] == expected_focus
    followup, resolution = memory.resolve("What reactions does this medication have?", context)
    assert resolution == ("MEMORY" if expected_focus else "UNRESOLVED_REFERENCE")
    assert "Amlodipine" not in followup


def test_unknown_product_stops_before_retrieval(alternate_terminology):
    retriever = Mock()
    graph = build_pipeline(alternate_terminology, {"bm25": retriever})
    result = graph.invoke({"user_query": "What are the side effects of Exampledrug?"})
    assert result["final_response"] == "Which medication, condition, or test do you mean?"
    retriever.search.assert_not_called()


@pytest.mark.parametrize("with_clinical", [False, True])
def test_scoped_experience_publication_keeps_evidence_lanes_separate(
    alternate_terminology, with_clinical
):
    statement = "Losartan can cause dizziness."
    clinical = evidence(text=statement)
    clinical.passage.title = "Losartan"
    patient = evidence("E2", text="I noticed dizziness after taking losartan.").passage.model_copy(
        update={"source_type": "patient_experience"}
    )
    ctx = request(clinical) if with_clinical else request()
    ctx.query = "How do documented adverse reactions of Cozaar compare with patient reports?"
    ctx.entities = ["Losartan"]
    ctx.medication_aliases = drug_aliases(alternate_terminology)
    ctx.patient_experience_evidence = [
        ExperienceEvidence(evidence_id="P1", passage=patient, rank=1)
    ]
    generator = Mock(metadata={})
    generator.generate.return_value = draft(claim(statement))
    generator.assess_answer_relevance.return_value = "ANSWER_RELEVANT"
    generator.summarize_experiences.return_value = {
        "observations": [
            {"text": "The writer noticed dizziness after taking losartan.", "evidence_id": "P1"}
        ]
    }
    generator.verify_experience.return_value.state = "SUPPORTED"
    answer = finalize(ctx, generator, supported, check)
    assert [row.evidence_id for row in answer.citations] == (["E1"] if with_clinical else [])
    assert [row.evidence_id for row in answer.patient_experience_citations] == ["P1"]
    assert {key for row in answer.verified_claims for key in row.verified_evidence_ids} == (
        {"E1"} if with_clinical else set()
    )
    assert answer.trust_score_v2.patient_score == 10
    assert answer.trust_score_v2.clinical_share == (0.5 if with_clinical else 0)


@pytest.mark.parametrize("with_clinical", [False, True])
@pytest.mark.parametrize("repair_supported", [False, True])
def test_failed_patient_drafts_are_audited_and_only_verified_repairs_publish(
    alternate_terminology, with_clinical, repair_supported
):
    statement = "Losartan can cause dizziness."
    clinical = evidence(text=statement)
    clinical.passage.title = "Losartan"
    source = evidence("E2", text="I noticed dizziness after taking losartan.").passage
    patient = source.model_copy(update={"source_type": "patient_experience"})
    ctx = request(clinical) if with_clinical else request()
    ctx.query = (
        "How do documented adverse reactions of Cozaar compare with patient reports?"
        if with_clinical
        else "What do patients report about taking Losartan?"
    )
    ctx.entities = ["Losartan"]
    ctx.medication_aliases = drug_aliases(alternate_terminology)
    ctx.experience_query_reason = "experience_requested"
    ctx.patient_experience_evidence = [
        ExperienceEvidence(evidence_id="P1", passage=patient, rank=1)
    ]
    generator = Mock(metadata={})
    generator.generate.return_value = draft(claim(statement))
    generator.assess_answer_relevance.return_value = "ANSWER_RELEVANT"
    generator.summarize_experiences.return_value = {
        "observations": [{"text": "The writer noticed dizziness daily.", "evidence_id": "P1"}]
    }
    generator.repair_experiences.return_value = {
        "observations": [{"text": "The writer noticed dizziness.", "evidence_id": "P1"}]
    }
    generator.verify_experience.side_effect = [
        SimpleNamespace(state="UNSUPPORTED", rationale="Private model rationale"),
        SimpleNamespace(state="SUPPORTED" if repair_supported else "UNSUPPORTED"),
    ]
    answer = finalize(ctx, generator, supported, check)
    generator.repair_experiences.assert_called_once()
    assert generator.verify_experience.call_count == 2
    decisions = answer.experience_metadata["experience_decisions"]
    assert decisions == [
        {"evidence_id": "P1", "result": "UNSUPPORTED"},
        {"evidence_id": "P1", "result": "PUBLISHED" if repair_supported else "UNSUPPORTED"},
    ]
    assert answer.trust_score_v2.unsupported_count == 0
    assert answer.trust_score_v2.patient_score == (10 if repair_supported else None)
    assert [cite.evidence_id for cite in answer.patient_experience_citations] == (
        ["P1"] if repair_supported else []
    )
    if with_clinical and not repair_supported:
        assert answer.answer_relevance == "PARTIALLY_RELEVANT"
        assert answer.trust_score_v2.relevance == "ANSWER_RELEVANT"
        assert answer.trust_score_v2.clinical_share == 1
    if not (with_clinical or repair_supported):
        assert answer.trust_score_v2.overall_score is None
