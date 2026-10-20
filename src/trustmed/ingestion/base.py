"""JSONL persistence shared by ingestion sources."""

from collections.abc import Iterable
from pathlib import Path

from trustmed.schemas import Document


def write_jsonl(documents: Iterable[Document], output: str | Path) -> int:
    """Write a fresh batch (overwrite, not append) and return its document count."""
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8") as handle:
        for document in documents:
            handle.write(document.model_dump_json() + "\n")
            count += 1
    return count
