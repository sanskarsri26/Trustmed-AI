from pathlib import Path

import pytest

from trustmed.orchestration.understanding import understand
from trustmed.schemas.entity import EntityType
from trustmed.terminology.curated import CuratedTerminology
from trustmed.terminology.extraction import stable_id

TERMS = CuratedTerminology(Path("configs/terminology_demo.yaml"))


@pytest.mark.parametrize(
    ("query", "roles"),
    [
        ("Compare FPG with OGTT", ["lab"]),
        ("Explain fasting plasma glucose testing", ["lab"]),
        ("What is an oral glucose tolerance test?", ["lab"]),
        ("Why measure urinary albumin?", ["lab"]),
        ("Explain the urine albumin to creatinine ratio", ["lab"]),
        ("How is UACR reported?", ["lab"]),
        ("Tell me about C peptide testing", ["lab"]),
        ("What do blood ketones measure?", ["lab"]),
        ("Where is the Lantus prescribing label?", ["drug"]),
        ("Discuss insulin glargine precautions", ["drug"]),
        ("What is glipizide used for?", ["drug"]),
        ("What are signs of hypoglycaemia?", ["clinical"]),
        ("Can pre-diabetes progress?", ["clinical"]),
        ("Describe low blood glucose symptoms", ["clinical"]),
        ("Metformin and C-peptide testing", ["drug", "lab"]),
        ("Blood ketones in prediabetes", ["clinical", "lab"]),
        ("Discuss Lantus and hypoglycemia", ["drug", "clinical"]),
        ("hello", []),
        ("insulin", []),
        ("What does it mean?", []),
        ("drug", []),
        ("insulation and daylight", []),
        ("My peptide necklace", []),
    ],
)
def test_contextual_routes_and_unknown_controls(query, roles):
    assert list(understand(query, TERMS).agent_candidates) == roles


def test_qualified_insulin_warning_does_not_hide_a_separate_bare_mention():
    assert not understand("insulin glargine label", TERMS).warnings
    assert understand("compare insulin glargine and insulin", TERMS).warnings


def test_existing_concept_ids_survive_the_lexicon_release_change():
    result = understand("BUN", TERMS).resolved_entities[0]
    assert result.entity_id == stable_id(
        EntityType.LABORATORY_TEST, "TrustMedAI", "diabetes-demo-v2", "blood-urea-nitrogen-test"
    )


def test_consumed_release_routes_remain_regressions_not_new_heldout_claims():
    from trustmed.evaluation.releases import verify_release

    _, cases = verify_release(Path("data/eval/releases/v2"))
    for case in cases:
        if case.split in {"validation", "test"}:
            assert list(understand(case.question, TERMS).agent_candidates) == [case.domain]


def test_recorded_followup_probe_suite():
    import json

    cases = json.loads(Path("configs/routing_followup_v1.json").read_text())["cases"]
    for case in cases:
        assert list(understand(case["question"], TERMS).agent_candidates) == case["expected_agents"]
