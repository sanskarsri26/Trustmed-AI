import hashlib
from datetime import datetime, timezone

import pytest

from trustmed.schemas import Document


@pytest.fixture
def make_document():
    def factory(text, title="Example", document_id="d1"):
        return Document(
            document_id=document_id,
            title=title,
            raw_text=text,
            source_name="MedlinePlus",
            source_type="authoritative_medical",
            url="https://medlineplus.gov/example.html",
            retrieved_at=datetime(2026, 10, 20, tzinfo=timezone.utc),
            published_at=datetime(2024, 1, 1, tzinfo=timezone.utc),
            content_hash=hashlib.sha256(text.encode()).hexdigest(),
            metadata={"evidence_kind": "reference", "custom": {"value": 1}},
        )

    return factory
