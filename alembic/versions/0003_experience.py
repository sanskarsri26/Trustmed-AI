"""Add a separate canonical patient-experience corpus."""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision = "0003_experience"
down_revision = "0002_knowledge"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "experience_documents",
        sa.Column("document_id", sa.Text, primary_key=True),
        sa.Column("record", JSONB, nullable=False),
    )
    op.create_table(
        "experience_chunks",
        sa.Column("chunk_id", sa.Text, primary_key=True),
        sa.Column(
            "document_id",
            sa.Text,
            sa.ForeignKey("experience_documents.document_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("record", JSONB, nullable=False),
    )
    op.create_index("ix_experience_chunks_document_id", "experience_chunks", ["document_id"])


def downgrade():
    op.drop_table("experience_chunks")
    op.drop_table("experience_documents")
