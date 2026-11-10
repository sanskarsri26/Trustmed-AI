"""Relational schema for immutable corpus and evaluation snapshots."""

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
    func,
)

from trustmed.db.base import JSON_META, Base

meta = Base.metadata
ts = DateTime(timezone=True)


def created():
    return Column("created_at", ts, nullable=False, server_default=func.now())


def details(name="details"):
    return Column(name, JSON_META, nullable=False)


def digest(name):
    return Column(name, String(64), nullable=False)


sources = Table(
    "sources",
    meta,
    Column("id", Text, primary_key=True),
    Column("name", Text, nullable=False),
    Column("source_type", Text, nullable=False),
    Column("base_url", Text, nullable=True),
    UniqueConstraint("name", "source_type"),
    details(),
    created(),
)

documents = Table(
    "documents",
    meta,
    Column("document_id", Text, primary_key=True),
    Column("source_id", ForeignKey("sources.id"), nullable=False, index=True),
    Column("title", Text),
    Column("url", Text),
    Column("source_identifier", Text),
    Column("retrieved_at", ts, nullable=False),
    Column("published_at", ts),
    Column("raw_text", Text, nullable=False),
    Column("cleaned_text", Text, nullable=False),
    digest("original_content_hash"),
    digest("cleaned_content_hash"),
    Column("cleanup_version", Text),
    details("raw_details"),
    details(),
    created(),
)

chunks = Table(
    "chunks",
    meta,
    Column("chunk_id", Text, primary_key=True),
    Column("document_id", ForeignKey("documents.document_id"), nullable=False, index=True),
    Column("chunk_index", Integer, nullable=False),
    Column("text", Text, nullable=False),
    Column("source_name", Text, nullable=False),
    Column("source_type", Text, nullable=False),
    Column("title", Text),
    Column("url", Text),
    Column("evidence_kind", Text),
    Column("retrieved_at", ts, nullable=False),
    Column("published_at", ts),
    Column("section_title", Text),
    Column("word_count", Integer, nullable=False),
    Column("char_count", Integer, nullable=False),
    Column("chunking_version", Text),
    details(),
    created(),
)

corpus_releases = Table(
    "corpus_releases",
    meta,
    Column("id", Text, primary_key=True),
    digest("manifest_hash"),
    digest("fingerprint"),
    digest("chunk_file_hash"),
    digest("chunk_fingerprint"),
    digest("raw_file_hash"),
    digest("cleaned_file_hash"),
    Column("document_count", Integer, nullable=False),
    Column("chunk_count", Integer, nullable=False),
    details(),
    created(),
)


def membership(name, key, target):
    return Table(
        name,
        meta,
        Column("release_id", ForeignKey("corpus_releases.id"), primary_key=True),
        Column(key, ForeignKey(target), primary_key=True),
        Column("ordinal", Integer, nullable=False),
        UniqueConstraint("release_id", "ordinal"),
    )


corpus_release_documents = membership(
    "corpus_release_documents", "document_id", "documents.document_id"
)
corpus_release_chunks = membership("corpus_release_chunks", "chunk_id", "chunks.chunk_id")

embedding_artifacts = Table(
    "embedding_artifacts",
    meta,
    Column("id", String(64), primary_key=True),
    Column("corpus_release_id", ForeignKey("corpus_releases.id"), nullable=False, index=True),
    Column("model_name", Text, nullable=False),
    Column("model_revision", Text, nullable=False),
    Column("dimension", Integer, nullable=False),
    Column("dtype", Text, nullable=False),
    Column("normalized", Boolean, nullable=False),
    Column("chunk_count", Integer, nullable=False),
    digest("chunk_file_hash"),
    digest("vectors_file_hash"),
    digest("metadata_file_hash"),
    digest("manifest_file_hash"),
    Column("artifact_location", Text, nullable=False),
    Column("sol_job_id", Text),
    details(),
    created(),
)

evaluation_releases = Table(
    "evaluation_releases",
    meta,
    Column("version", Text, primary_key=True),
    Column("fingerprint", String(64), nullable=False, unique=True),
    details(),
    created(),
)

evaluation_questions = Table(
    "evaluation_questions",
    meta,
    Column("release_version", ForeignKey("evaluation_releases.version"), primary_key=True),
    Column("question_id", Text, primary_key=True),
    Column("ordinal", Integer, nullable=False),
    Column("question", Text, nullable=False),
    Column("dataset", Text, nullable=False),
    Column("split", Text, nullable=False, index=True),
    Column("source", Text, nullable=False),
    Column("domain", Text, nullable=False),
    Column("review_status", Text, nullable=False),
    Column("judgment_version", Text, nullable=False),
    UniqueConstraint("release_version", "ordinal"),
    details(),
)

evaluation_relevance_judgments = Table(
    "evaluation_relevance_judgments",
    meta,
    Column("release_version", Text, primary_key=True),
    Column("question_id", Text, primary_key=True),
    Column("ordinal", Integer, primary_key=True),
    Column("document_id", ForeignKey("documents.document_id"), nullable=False),
    Column("section_title", Text),
    Column("chunk_id", ForeignKey("chunks.chunk_id")),
    Column("judgment_type", Text, nullable=False),
    Column("judgment_version", Text, nullable=False),
    Column("review_status", Text, nullable=False),
    ForeignKeyConstraint(
        ["release_version", "question_id"],
        ["evaluation_questions.release_version", "evaluation_questions.question_id"],
    ),
    details(),
)
