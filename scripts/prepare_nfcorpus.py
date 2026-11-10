"""Verify and convert the official BEIR NFCorpus archive for held-out retrieval evaluation."""

import argparse
import csv
import hashlib
import io
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile

import requests

from trustmed.evaluation.benchmark_agent import validate_questions, write_records
from trustmed.jsonl import write_jsonl
from trustmed.preprocessing.chunking import chunk_document
from trustmed.retrieval.config import load_retrieval_config
from trustmed.schemas import Document
from trustmed.schemas.common import SourceType

URL = "https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/nfcorpus.zip"
EXPECTED_MD5 = "a89dba18a62ef92f7d323ec890a0d38d"
ARCHIVE_DATE = datetime(2021, 1, 13, tzinfo=timezone.utc)


def archive_rows(archive, name):
    with archive.open("nfcorpus/" + name) as handle:
        for number, line in enumerate(io.TextIOWrapper(handle, encoding="utf-8"), 1):
            try:
                row = json.loads(line)
            except ValueError as exc:
                raise ValueError(f"{name}: invalid JSON at line {number}") from exc
            if not isinstance(row, dict):
                raise ValueError(f"{name}: expected an object at line {number}")
            yield row


def convert(archive_path, output, config_path, split):
    archive_path, output, config_path = Path(archive_path), Path(output), Path(config_path)
    if split not in {"dev", "test"}:
        raise ValueError("split must be dev or test")
    if output.exists():
        raise ValueError("output directory already exists")
    if hashlib.md5(archive_path.read_bytes()).hexdigest() != EXPECTED_MD5:
        raise ValueError("NFCorpus archive MD5 differs from the official BEIR listing")
    config = load_retrieval_config(config_path)
    with ZipFile(archive_path) as archive:
        corpus_rows = list(archive_rows(archive, "corpus.jsonl"))
        query_rows = list(archive_rows(archive, "queries.jsonl"))
        with archive.open(f"nfcorpus/qrels/{split}.tsv") as handle:
            judgments = list(csv.DictReader(io.TextIOWrapper(handle), delimiter="\t"))

    documents = []
    seen_documents = set()
    for row in corpus_rows:
        key = row["_id"]
        if not isinstance(key, str) or not key or key in seen_documents:
            raise ValueError("missing or duplicate NFCorpus document ID")
        seen_documents.add(key)
        title, body = row.get("title", ""), row.get("text", "")
        if not isinstance(title, str) or not isinstance(body, str):
            raise ValueError("NFCorpus title and text must be strings")
        text = "\n\n".join(part for part in (title.strip(), body.strip()) if part)
        if not text:
            raise ValueError("empty NFCorpus document: " + key)
        documents.append(
            Document(
                document_id=key,
                source_name="NFCorpus BEIR scientific article",
                source_type=SourceType.AUTHORITATIVE_MEDICAL,
                title=title or None,
                url=(row.get("metadata") or {}).get("url"),
                raw_text=text,
                retrieved_at=ARCHIVE_DATE,
                content_hash=hashlib.sha256(text.encode("utf-8")).hexdigest(),
                metadata={
                    "origin": URL,
                    "archive_md5": EXPECTED_MD5,
                    "timestamp_role": "BEIR archive file date, not article retrieval time",
                },
            )
        )
    queries = {}
    for row in query_rows:
        key, text = row["_id"], row["text"]
        if not isinstance(key, str) or not key or key in queries or not isinstance(text, str):
            raise ValueError("missing or duplicate NFCorpus query ID or invalid text")
        queries[key] = text
    grades = defaultdict(dict)
    seen_pairs = set()
    for row in judgments:
        query_id, document_id = row["query-id"], row["corpus-id"]
        if query_id not in queries or document_id not in seen_documents:
            raise ValueError("qrel refers to an unknown query or document")
        if (query_id, document_id) in seen_pairs:
            raise ValueError("duplicate qrel pair")
        seen_pairs.add((query_id, document_id))
        grade = int(row["score"])
        if grade < 0:
            raise ValueError("negative relevance grade")
        if grade:
            grades[query_id][document_id] = grade
    questions = []
    for key in sorted(grades):
        if not grades[key]:
            raise ValueError("query has no positive qrels: " + key)
        ordered = dict(sorted(grades[key].items()))
        questions.append(
            {
                "id": "nfcorpus:" + key,
                "dataset": "nfcorpus",
                "split": split,
                "source": URL + " md5:" + EXPECTED_MD5,
                "question": queries[key],
                "relevant_document_ids": list(ordered),
                "relevance_grades": ordered,
            }
        )
    validate_questions(questions)
    chunks = [
        chunk for document in documents for chunk in chunk_document(document, config.chunking)
    ]
    output.mkdir(parents=True)
    write_jsonl(documents, output / "documents.jsonl")
    write_jsonl(chunks, output / "chunks.jsonl")
    write_records(questions, output / "questions.jsonl")
    manifest = {
        "dataset": "BEIR NFCorpus",
        "split": split,
        "source": URL,
        "archive_md5": EXPECTED_MD5,
        "archive_sha256": hashlib.sha256(archive_path.read_bytes()).hexdigest(),
        "config_sha256": hashlib.sha256(config_path.read_bytes()).hexdigest(),
        "documents": len(documents),
        "chunks": len(chunks),
        "questions": len(questions),
        "qrels": sum(len(q["relevant_document_ids"]) for q in questions),
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=Path("data/benchmarks/nfcorpus.zip"))
    parser.add_argument("--config", type=Path, default=Path("configs/retrieval.yaml"))
    parser.add_argument("--split", choices=("dev", "test"), default="test")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--download", action="store_true", help="download the pinned archive")
    args = parser.parse_args()
    try:
        if args.download and not args.archive.exists():
            args.archive.parent.mkdir(parents=True, exist_ok=True)
            response = requests.get(URL, timeout=120)
            response.raise_for_status()
            args.archive.write_bytes(response.content)
        convert(args.archive, args.output, args.config, args.split)
    except (OSError, ValueError, KeyError, requests.RequestException) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
