"""Profile and stage the official Druglib diabetes subset for local research."""

import argparse
import csv
import json
import re
from collections import Counter
from datetime import datetime
from html import unescape
from io import TextIOWrapper
from pathlib import Path
from zipfile import ZipFile

from sqlalchemy import text

from trustmed.db.experience import ExperienceRepository, chunks, documents
from trustmed.db.session import database_engine, session_factory
from trustmed.ingestion.experience import CONTACT, digest
from trustmed.jsonl import write_jsonl
from trustmed.preprocessing.chunking import chunk_document
from trustmed.schemas import Document
from trustmed.schemas.common import SourceType

RELEASE = "experience-druglib-v1"
SCHEMA = "experience_druglib_v1"
DOI = "https://doi.org/10.24432/C55G6J"
NARRATIVES = ("benefitsReview", "sideEffectsReview", "commentsReview")
METFORMIN = {"metformin", "metformin-extended-release", "glucophage", "glucophage-xr"}
OTHER_DRUGS = {"actos", "byetta", "lantus"}
TYPE2 = re.compile(r"\b(?:type (?:2|ii) diabetes|diabetes(?: mellitus)? type (?:2|ii))\b")
PRIVATE_DETAIL = re.compile(
    r"\b(?i:my name is|i live at|my address is|medical record number)\b|"
    r"\b(?:Dr\.?|Mr\.?|Mrs\.?|Ms\.?) [A-Z][a-z]+\b"
)


def clean(value):
    return " ".join(unescape(value or "").split())


def read_archive(path):
    with ZipFile(path) as archive:
        for split in ("train", "test"):
            name = f"drugLib{split.title()}_raw.tsv"
            with TextIOWrapper(archive.open(name), encoding="utf-8-sig") as stream:
                for row in csv.DictReader(stream, delimiter="\t"):
                    yield split, row


def prepare(rows, retrieved_at):
    stats = Counter()
    conditions, medications, all_narratives, selected_narratives = set(), set(), set(), set()
    docs = []
    for split, row in rows:
        stats["records"] += 1
        stats[split] += 1
        drug = clean(row["urlDrugName"]).casefold()
        condition = clean(row["condition"])
        normalized = condition.casefold()
        medications.add(drug)
        conditions.add(normalized)
        identified_type2 = bool(TYPE2.search(normalized))
        related = "diabet" in normalized or drug in METFORMIN or drug in OTHER_DRUGS
        stats["metformin"] += drug in {"metformin", "metformin-extended-release"}
        stats["metformin_family"] += drug in METFORMIN
        stats["other_diabetes_medications"] += drug in OTHER_DRUGS
        stats["explicit_type2"] += identified_type2
        stats["other_diabetes_related"] += related and not identified_type2
        snippets = tuple(clean(row[field]) for field in NARRATIVES)
        normalized_snippets = tuple(value.casefold() for value in snippets)
        if not any(snippets):
            stats["empty_narrative"] += 1
            continue
        stats["nonempty_narrative"] += 1
        stats["duplicate_narratives_archive"] += normalized_snippets in all_narratives
        all_narratives.add(normalized_snippets)
        if not related:
            continue
        if any(PRIVATE_DETAIL.search(value) for value in snippets):
            stats["privacy_exclusions"] += 1
            continue
        redacted = tuple(CONTACT.sub("[redacted]", value) for value in snippets)
        stats["reviews_redacted"] += redacted != snippets
        signature = tuple(value.casefold() for value in redacted)
        if signature in selected_narratives:
            stats["pilot_duplicates"] += 1
            continue
        selected_narratives.add(signature)
        review_id = row[""]
        medication = "metformin" if drug in METFORMIN else drug
        title = f"Druglib historical review — {medication}"
        parts = [f"Reviewed medication: {medication}.", f"Reported condition: {condition}."]
        parts.extend(
            f"{label}: {value}"
            for label, value in zip(("Benefits", "Side effects", "Comments"), redacted, strict=True)
            if value
        )
        body = " ".join(parts)
        docs.append(
            Document(
                document_id=f"druglib-461-{review_id}",
                source_name="UCI Drug Reviews (Druglib.com)",
                source_type=SourceType.PATIENT_EXPERIENCE,
                title=title,
                url=DOI,
                raw_text=body,
                retrieved_at=retrieved_at,
                content_hash=digest(body),
                metadata={
                    "dataset_id": 461,
                    "review_id": review_id,
                    "split": split,
                    "release_id": RELEASE,
                    "classification": "real_historical_review",
                    "original_drug": row["urlDrugName"],
                    "original_condition": row["condition"],
                    "condition_category": "type_2_diabetes" if identified_type2 else None,
                    "narratives": dict(zip(NARRATIVES, redacted, strict=True)),
                    "ratings": {
                        key: row[key] for key in ("rating", "effectiveness", "sideEffects")
                    },
                    "topics": [medication],
                    "evidence_kind": "anecdotal",
                },
            )
        )
    for key in ("empty_narrative", "privacy_exclusions", "pilot_duplicates", "reviews_redacted"):
        stats.setdefault(key, 0)
    stats.update({"distinct_medications": len(medications), "distinct_conditions": len(conditions)})
    records = [chunk for doc in docs for chunk in chunk_document(doc)]
    return docs, records, dict(stats)


def persist(docs, records):
    """Keep the pilot out of the default browser experience tables."""
    engine = database_engine().execution_options(schema_translate_map={None: SCHEMA})
    with engine.begin() as connection:
        connection.execute(text("CREATE SCHEMA IF NOT EXISTS experience_druglib_v1"))
        documents.create(connection, checkfirst=True)
        chunks.create(connection, checkfirst=True)
    with session_factory(engine).begin() as session:
        ExperienceRepository(session).import_snapshot(docs, records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--retrieved-at", type=datetime.fromisoformat, required=True)
    parser.add_argument("--persist", action="store_true")
    args = parser.parse_args()
    if args.retrieved_at.utcoffset() is None:
        parser.error("--retrieved-at must include a timezone")
    docs, records, stats = prepare(read_archive(args.archive), args.retrieved_at)
    args.output.mkdir(parents=True, exist_ok=False)
    write_jsonl(docs, args.output / "documents.jsonl")
    write_jsonl(records, args.output / "chunks.jsonl")
    if args.persist:
        persist(docs, records)
    print(json.dumps({"release": RELEASE, "documents": len(docs), "chunks": len(records), **stats}))


if __name__ == "__main__":
    main()
