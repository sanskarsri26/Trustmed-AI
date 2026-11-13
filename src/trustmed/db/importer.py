"""Validate local artifacts and prepare one atomic, repeatable database import."""

import json
import re
from urllib.parse import urlsplit

from trustmed.db import models as db
from trustmed.evaluation.benchmark_agent import fingerprint, read_records
from trustmed.evaluation.releases import verify_release
from trustmed.ingestion.medlineplus import content_hash
from trustmed.jsonl import read_jsonl
from trustmed.retrieval.batch_embeddings import file_hash, load_corpus_embeddings
from trustmed.schemas import Document
from trustmed.schemas.common import SourceType


def unique_by(records, attr):
    result = {}
    for record in records:
        key = getattr(record, attr)
        if key in result:
            raise ValueError(f"Duplicate {attr}: {key}")
        result[key] = record
    return result


def prepare_import(args, dense_config):
    """Read and validate all artifacts before any database writes."""
    raw = unique_by(read_jsonl(args.raw, Document), "document_id")
    docs = unique_by(read_jsonl(args.documents, Document), "document_id")
    if any(
        row.source_type != SourceType.AUTHORITATIVE_MEDICAL
        for records in (raw, docs)
        for row in records.values()
    ):
        raise ValueError("Clinical corpus import requires authoritative documents")
    if not docs or raw.keys() != docs.keys():
        raise ValueError("Raw and cleaned document IDs differ")
    ledger = read_records(args.manifest)
    included = {}
    for row in ledger:
        if row.get("included"):
            key = row["document_id"]
            if key in included:
                raise ValueError(f"Duplicate manifest document: {key}")
            included[key] = row
    if included.keys() != raw.keys():
        raise ValueError("Corpus ledger membership differs from document files")
    summary = json.loads(args.summary.read_text(encoding="utf-8"))
    raw_hash = file_hash(args.raw)
    if summary["documents_sha256"] != raw_hash:
        raise ValueError("Raw document file SHA-256 differs from corpus summary")
    cleaned_fingerprint = fingerprint(read_records(args.documents))
    if args.preflight:
        preflight = json.loads(args.preflight.read_text(encoding="utf-8"))
        if preflight["leakage"]["corpus_sha256"] != cleaned_fingerprint:
            raise ValueError("Cleaned corpus fingerprint differs from verified preflight")

    chunks, vectors, artifact = load_corpus_embeddings(
        args.chunks,
        args.embeddings,
        model=dense_config.model_name,
        revision=dense_config.revision,
        normalize=dense_config.normalize_embeddings,
    )
    if vectors.shape[1] < 1 or artifact["dtype"] != "float32":
        raise ValueError("Invalid embedding dimension or dtype")
    release, questions = verify_release(args.evaluation)
    sources, documents, chunk_rows, judgments, question_rows = {}, [], [], [], []
    for key, cleaned in docs.items():
        original = raw[key]
        fields = {"raw_text", "content_hash", "metadata"}
        if original.model_dump(exclude=fields) != cleaned.model_dump(exclude=fields):
            raise ValueError(f"Source provenance changed during cleanup: {key}")
        entry = included[key]
        if (
            content_hash(original.raw_text) != original.content_hash
            or content_hash(cleaned.raw_text) != cleaned.content_hash
            or entry["content_hash"] != original.content_hash
            or entry["source_name"] != original.source_name
            or entry["source_type"] != original.source_type.value
            or entry["url"] != original.url
            or entry["title"] != original.title
        ):
            raise ValueError(f"Document content or ledger provenance mismatch: {key}")
        cleanup = cleaned.metadata.get("cleanup", {})
        if (
            cleanup.get("original_content_hash") != original.content_hash
            or cleanup.get("cleaned_content_hash") != cleaned.content_hash
        ):
            raise ValueError(f"Cleanup provenance mismatch: {key}")
        source_type = original.source_type.value
        source_id = fingerprint([original.source_name, source_type])
        url = urlsplit(original.url or "")
        base_url = f"{url.scheme}://{url.netloc}" if url.netloc else None
        source = dict(
            id=source_id,
            name=original.source_name,
            source_type=source_type,
            base_url=base_url,
            details={},
        )
        if sources.setdefault(source_id, source) != source:
            raise ValueError(f"Inconsistent source origin: {source['name']}")
        documents.append(
            dict(
                document_id=key,
                source_id=source_id,
                title=cleaned.title,
                url=cleaned.url,
                source_identifier=cleaned.metadata.get("source_identifier"),
                retrieved_at=cleaned.retrieved_at,
                published_at=cleaned.published_at,
                raw_text=original.raw_text,
                cleaned_text=cleaned.raw_text,
                original_content_hash=original.content_hash,
                cleaned_content_hash=cleaned.content_hash,
                cleanup_version=cleanup.get("version"),
                raw_details=original.metadata,
                details=cleaned.metadata,
            )
        )
    positions = set()
    for c in chunks:
        parent = docs.get(c.document_id)
        if parent is None:
            raise ValueError(f"Chunk has missing document foreign key: {c.chunk_id}")
        if (
            c.metadata.get("parent_document_content_hash") != parent.content_hash
            or c.metadata.get("original_document_content_hash") != raw[c.document_id].content_hash
            or any(
                getattr(c, field) != getattr(parent, field)
                for field in (
                    "source_name",
                    "source_type",
                    "title",
                    "url",
                    "retrieved_at",
                    "published_at",
                )
            )
            or c.metadata.get("word_count") != len(c.text.split())
            or c.metadata.get("char_count") != len(c.text)
        ):
            raise ValueError(f"Chunk provenance or counts differ: {c.chunk_id}")
        position = (c.document_id, c.chunk_index)
        if position in positions:
            raise ValueError(f"Duplicate document/chunk index: {position}")
        positions.add(position)
        values = c.model_dump(exclude={"metadata"})
        values["source_type"] = c.source_type.value
        chunk_rows.append(
            dict(
                **values,
                section_title=c.metadata.get("section_title"),
                word_count=len(c.text.split()),
                char_count=len(c.text),
                chunking_version=c.metadata.get("chunking_version"),
                details=c.metadata,
            )
        )
    version = release["eval_version"]
    for i, q in enumerate(questions):
        question_rows.append(
            dict(
                release_version=version,
                question_id=q.id,
                ordinal=i,
                question=q.question,
                dataset=q.dataset,
                split=q.split,
                source=q.source,
                domain=q.domain,
                review_status=q.review_status,
                judgment_version=q.judgment_version,
                details={},
            )
        )
        labels = [(d, None, "document") for d in q.relevant_document_ids]
        labels += [(s.document_id, s.section_title, "section") for s in q.relevant_sections]
        for ordinal, (doc_id, section, kind) in enumerate(labels):
            if doc_id not in docs:
                raise ValueError(f"Judgment has missing document foreign key: {q.id}")
            judgments.append(
                dict(
                    release_version=version,
                    question_id=q.id,
                    ordinal=ordinal,
                    document_id=doc_id,
                    section_title=section,
                    chunk_id=None,
                    judgment_type=kind,
                    judgment_version=q.judgment_version,
                    review_status=q.review_status,
                    details={},
                )
            )
    manifest_hash = file_hash(args.embeddings / "manifest.json")
    sol_job = args.sol_job_id
    if not sol_job and (match := re.fullmatch(r"expanded-.+-(\d+)", args.embeddings.name)):
        sol_job = match[1]
    release_id = args.release_id
    return {
        db.sources: list(sources.values()),
        db.documents: documents,
        db.chunks: chunk_rows,
        db.corpus_releases: [
            dict(
                id=release_id,
                manifest_hash=file_hash(args.manifest),
                fingerprint=cleaned_fingerprint,
                chunk_file_hash=artifact["chunks_sha256"],
                raw_file_hash=raw_hash,
                cleaned_file_hash=file_hash(args.documents),
                chunk_fingerprint=fingerprint([c.model_dump(mode="json") for c in chunks]),
                document_count=len(docs),
                chunk_count=len(chunks),
                details={"ledger": ledger, "summary": summary},
            )
        ],
        db.corpus_release_documents: [
            dict(release_id=release_id, document_id=key, ordinal=i) for i, key in enumerate(docs)
        ],
        db.corpus_release_chunks: [
            dict(release_id=release_id, chunk_id=c.chunk_id, ordinal=i)
            for i, c in enumerate(chunks)
        ],
        db.embedding_artifacts: [
            dict(
                id=manifest_hash,
                corpus_release_id=release_id,
                model_name=artifact["model"],
                model_revision=artifact["revision"],
                dimension=artifact["dimension"],
                dtype=artifact["dtype"],
                normalized=artifact["normalized"],
                chunk_count=artifact["rows"],
                chunk_file_hash=artifact["chunks_sha256"],
                vectors_file_hash=artifact["files"]["vectors.npy"],
                metadata_file_hash=artifact["files"]["metadata.jsonl"],
                manifest_file_hash=manifest_hash,
                artifact_location=args.embeddings.as_posix(),
                sol_job_id=sol_job,
                details=artifact,
            )
        ],
        db.evaluation_releases: [
            dict(version=version, fingerprint=release["sha256"], details=release)
        ],
        db.evaluation_questions: question_rows,
        db.evaluation_relevance_judgments: judgments,
    }
