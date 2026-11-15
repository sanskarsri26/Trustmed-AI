import json
from pathlib import Path

import pytest

from scripts.check_trustscore_discrimination import prepare, score
from trustmed.evaluation.provenance import file_sha256


def test_challenge_construction_freezes_both_polarities_and_source_hash(tmp_path):
    source = tmp_path / "predictions.jsonl"
    rows = [
        {
            "system": "trustmed",
            "question_id": f"q{i}",
            "claims": [
                {"id": "G1", "text": f"Test marker {i} is measured.", "citation_ids": ["E1"]}
            ],
        }
        for i in range(6)
    ]
    source.write_text("".join(json.dumps(row) + "\n" for row in rows))
    target = tmp_path / "challenge.json"
    prepare(source, target)
    result = json.loads(target.read_text())
    assert len(result["cases"]) == 12
    assert sum(c["constructed_expected_label"] for c in result["cases"]) == 6
    assert result["predictions_sha256"] == file_sha256(source)
    assert all(
        " is not " in c["claim_text"] for c in result["cases"] if c["construction"] == "negated"
    )
    with pytest.raises(FileExistsError):
        prepare(source, target)


def test_wrong_labels_are_rejected_before_provider_or_calibration_loading(tmp_path):
    source = tmp_path / "predictions.jsonl"
    source.write_text("")
    challenge = tmp_path / "challenge.json"
    challenge.write_text(
        json.dumps(
            {
                "predictions_path": str(source),
                "predictions_sha256": file_sha256(source),
                "cases": [{"id": "expected"}],
            }
        )
    )
    labels = tmp_path / "labels.json"
    labels.write_text(
        json.dumps(
            {
                "challenge_sha256": file_sha256(challenge),
                "labels": [{"id": "wrong", "support_label": 1}],
            }
        )
    )
    with pytest.raises(ValueError, match="exact challenge"):
        score(challenge, Path("absent_calibration.json"), tmp_path / "out", labels)
