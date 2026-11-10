"""Initial relational persistence for corpus and evaluation releases."""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "corpus_releases",
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("manifest_hash", sa.String(length=64), nullable=False),
        sa.Column("fingerprint", sa.String(length=64), nullable=False),
        sa.Column("chunk_file_hash", sa.String(length=64), nullable=False),
        sa.Column("chunk_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("raw_file_hash", sa.String(length=64), nullable=False),
        sa.Column("cleaned_file_hash", sa.String(length=64), nullable=False),
        sa.Column("document_count", sa.Integer(), nullable=False),
        sa.Column("chunk_count", sa.Integer(), nullable=False),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_corpus_releases")),
    )
    op.create_table(
        "evaluation_releases",
        sa.Column("version", sa.Text(), nullable=False),
        sa.Column("fingerprint", sa.String(length=64), nullable=False),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("version", name=op.f("pk_evaluation_releases")),
        sa.UniqueConstraint("fingerprint", name=op.f("uq_evaluation_releases_fingerprint")),
    )
    op.create_table(
        "sources",
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("source_type", sa.Text(), nullable=False),
        sa.Column("base_url", sa.Text(), nullable=True),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sources")),
        sa.UniqueConstraint("name", "source_type", name=op.f("uq_sources_name")),
    )
    op.create_table(
        "documents",
        sa.Column("document_id", sa.Text(), nullable=False),
        sa.Column("source_id", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=True),
        sa.Column("url", sa.Text(), nullable=True),
        sa.Column("source_identifier", sa.Text(), nullable=True),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("cleaned_text", sa.Text(), nullable=False),
        sa.Column("original_content_hash", sa.String(length=64), nullable=False),
        sa.Column("cleaned_content_hash", sa.String(length=64), nullable=False),
        sa.Column("cleanup_version", sa.Text(), nullable=True),
        sa.Column("raw_details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["source_id"], ["sources.id"], name=op.f("fk_documents_source_id_sources")
        ),
        sa.PrimaryKeyConstraint("document_id", name=op.f("pk_documents")),
    )
    op.create_index(op.f("ix_documents_source_id"), "documents", ["source_id"], unique=False)
    op.create_table(
        "embedding_artifacts",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("corpus_release_id", sa.Text(), nullable=False),
        sa.Column("model_name", sa.Text(), nullable=False),
        sa.Column("model_revision", sa.Text(), nullable=False),
        sa.Column("dimension", sa.Integer(), nullable=False),
        sa.Column("dtype", sa.Text(), nullable=False),
        sa.Column("normalized", sa.Boolean(), nullable=False),
        sa.Column("chunk_count", sa.Integer(), nullable=False),
        sa.Column("chunk_file_hash", sa.String(length=64), nullable=False),
        sa.Column("vectors_file_hash", sa.String(length=64), nullable=False),
        sa.Column("metadata_file_hash", sa.String(length=64), nullable=False),
        sa.Column("manifest_file_hash", sa.String(length=64), nullable=False),
        sa.Column("artifact_location", sa.Text(), nullable=False),
        sa.Column("sol_job_id", sa.Text(), nullable=True),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["corpus_release_id"],
            ["corpus_releases.id"],
            name=op.f("fk_embedding_artifacts_corpus_release_id_corpus_releases"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_embedding_artifacts")),
    )
    op.create_index(
        op.f("ix_embedding_artifacts_corpus_release_id"),
        "embedding_artifacts",
        ["corpus_release_id"],
        unique=False,
    )
    op.create_table(
        "evaluation_questions",
        sa.Column("release_version", sa.Text(), nullable=False),
        sa.Column("question_id", sa.Text(), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("dataset", sa.Text(), nullable=False),
        sa.Column("split", sa.Text(), nullable=False),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("domain", sa.Text(), nullable=False),
        sa.Column("review_status", sa.Text(), nullable=False),
        sa.Column("judgment_version", sa.Text(), nullable=False),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(
            ["release_version"],
            ["evaluation_releases.version"],
            name=op.f("fk_evaluation_questions_release_version_evaluation_releases"),
        ),
        sa.PrimaryKeyConstraint(
            "release_version", "question_id", name=op.f("pk_evaluation_questions")
        ),
        sa.UniqueConstraint(
            "release_version", "ordinal", name=op.f("uq_evaluation_questions_release_version")
        ),
    )
    op.create_index(
        op.f("ix_evaluation_questions_split"), "evaluation_questions", ["split"], unique=False
    )
    op.create_table(
        "chunks",
        sa.Column("chunk_id", sa.Text(), nullable=False),
        sa.Column("document_id", sa.Text(), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("source_name", sa.Text(), nullable=False),
        sa.Column("source_type", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=True),
        sa.Column("url", sa.Text(), nullable=True),
        sa.Column("evidence_kind", sa.Text(), nullable=True),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("section_title", sa.Text(), nullable=True),
        sa.Column("word_count", sa.Integer(), nullable=False),
        sa.Column("char_count", sa.Integer(), nullable=False),
        sa.Column("chunking_version", sa.Text(), nullable=True),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["document_id"], ["documents.document_id"], name=op.f("fk_chunks_document_id_documents")
        ),
        sa.PrimaryKeyConstraint("chunk_id", name=op.f("pk_chunks")),
    )
    op.create_index(op.f("ix_chunks_document_id"), "chunks", ["document_id"], unique=False)
    op.create_table(
        "corpus_release_documents",
        sa.Column("release_id", sa.Text(), nullable=False),
        sa.Column("document_id", sa.Text(), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["documents.document_id"],
            name=op.f("fk_corpus_release_documents_document_id_documents"),
        ),
        sa.ForeignKeyConstraint(
            ["release_id"],
            ["corpus_releases.id"],
            name=op.f("fk_corpus_release_documents_release_id_corpus_releases"),
        ),
        sa.PrimaryKeyConstraint(
            "release_id", "document_id", name=op.f("pk_corpus_release_documents")
        ),
        sa.UniqueConstraint(
            "release_id", "ordinal", name=op.f("uq_corpus_release_documents_release_id")
        ),
    )
    op.create_table(
        "corpus_release_chunks",
        sa.Column("release_id", sa.Text(), nullable=False),
        sa.Column("chunk_id", sa.Text(), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["chunk_id"], ["chunks.chunk_id"], name=op.f("fk_corpus_release_chunks_chunk_id_chunks")
        ),
        sa.ForeignKeyConstraint(
            ["release_id"],
            ["corpus_releases.id"],
            name=op.f("fk_corpus_release_chunks_release_id_corpus_releases"),
        ),
        sa.PrimaryKeyConstraint("release_id", "chunk_id", name=op.f("pk_corpus_release_chunks")),
        sa.UniqueConstraint(
            "release_id", "ordinal", name=op.f("uq_corpus_release_chunks_release_id")
        ),
    )
    op.create_table(
        "evaluation_relevance_judgments",
        sa.Column("release_version", sa.Text(), nullable=False),
        sa.Column("question_id", sa.Text(), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("document_id", sa.Text(), nullable=False),
        sa.Column("section_title", sa.Text(), nullable=True),
        sa.Column("chunk_id", sa.Text(), nullable=True),
        sa.Column("judgment_type", sa.Text(), nullable=False),
        sa.Column("judgment_version", sa.Text(), nullable=False),
        sa.Column("review_status", sa.Text(), nullable=False),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(
            ["chunk_id"],
            ["chunks.chunk_id"],
            name=op.f("fk_evaluation_relevance_judgments_chunk_id_chunks"),
        ),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["documents.document_id"],
            name=op.f("fk_evaluation_relevance_judgments_document_id_documents"),
        ),
        sa.ForeignKeyConstraint(
            ["release_version", "question_id"],
            ["evaluation_questions.release_version", "evaluation_questions.question_id"],
            name=op.f("fk_evaluation_relevance_judgments_release_version_evaluation_questions"),
        ),
        sa.PrimaryKeyConstraint(
            "release_version",
            "question_id",
            "ordinal",
            name=op.f("pk_evaluation_relevance_judgments"),
        ),
    )
    # ### end Alembic commands ###


def downgrade():
    op.drop_table("evaluation_relevance_judgments")
    op.drop_table("corpus_release_chunks")
    op.drop_table("corpus_release_documents")
    op.drop_table("chunks")
    op.drop_table("evaluation_questions")
    op.drop_table("embedding_artifacts")
    op.drop_table("documents")
    op.drop_table("sources")
    op.drop_table("evaluation_releases")
    op.drop_table("corpus_releases")
