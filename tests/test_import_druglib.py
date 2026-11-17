from datetime import UTC, datetime

from scripts.import_druglib import DOI, RELEASE, prepare


def test_druglib_pilot_preserves_source_and_excludes_duplicates_and_identifiers():
    sample = {
        "": "1",
        "urlDrugName": "glucophage",
        "condition": "diabetes",
        "benefitsReview": "No change noticed.",
        "sideEffectsReview": "None reported.",
        "commentsReview": "I took it daily. Email test@example.test.",
        "rating": "5",
        "effectiveness": "Moderately Effective",
        "sideEffects": "No Side Effects",
    }
    inputs = [
        ("train", sample),
        ("test", sample | {"": "2"}),
        ("test", sample | {"": "3", "commentsReview": "My name is Example Person."}),
        ("test", sample | {"": "4", "urlDrugName": "other", "condition": "other"}),
    ]
    prepared = prepare(inputs, datetime(2026, 11, 17, tzinfo=UTC))
    assert prepared == prepare(inputs, datetime(2026, 11, 17, tzinfo=UTC))
    docs, chunks, stats = prepared
    assert len(docs) == len(chunks) == 1
    doc = docs[0]
    assert doc.url == DOI and doc.published_at is None
    assert doc.metadata["review_id"] == "1"
    assert doc.metadata["split"] == "train"
    assert doc.metadata["original_drug"] == "glucophage"
    assert doc.metadata["condition_category"] is None
    assert doc.metadata["release_id"] == RELEASE
    assert "metformin" in doc.raw_text and "[redacted]" in doc.raw_text
    assert "test@example.test" not in str(doc.model_dump())
    assert stats["privacy_exclusions"] == stats["pilot_duplicates"] == 1
