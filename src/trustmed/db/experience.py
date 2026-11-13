"""Canonical PostgreSQL storage isolated from clinical corpus release tables."""

from sqlalchemy import Column, ForeignKey, Table, Text, select
from sqlalchemy.dialects.postgresql import insert

from trustmed.db.base import JSON_META, Base
from trustmed.schemas import Chunk, Document
from trustmed.schemas.common import SourceType

documents = Table(
    "experience_documents",
    Base.metadata,
    Column("document_id", Text, primary_key=True),
    Column("record", JSON_META, nullable=False),
)
chunks = Table(
    "experience_chunks",
    Base.metadata,
    Column("chunk_id", Text, primary_key=True),
    Column(
        "document_id",
        ForeignKey("experience_documents.document_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("record", JSON_META, nullable=False),
)


class ExperienceRepository:
    def __init__(self, session):
        self.session = session

    def import_snapshot(self, document_rows: list[Document], chunk_rows: list[Chunk]):
        parents = {row.document_id: row for row in document_rows}
        if any(row.source_type != SourceType.PATIENT_EXPERIENCE for row in document_rows):
            raise ValueError("Experience storage accepts only patient-experience documents")
        if any(
            row.source_type != SourceType.PATIENT_EXPERIENCE
            or row.document_id not in parents
            or row.url != parents[row.document_id].url
            or row.text not in " ".join(parents[row.document_id].raw_text.split())
            for row in chunk_rows
        ):
            raise ValueError("Experience chunk provenance does not match its document")
        for table, records, key in (
            (documents, document_rows, "document_id"),
            (chunks, chunk_rows, "chunk_id"),
        ):
            for row in records:
                identifier = getattr(row, key)
                values = {key: identifier, "record": row.model_dump(mode="json")}
                if table is chunks:
                    values["document_id"] = row.document_id
                self.session.execute(insert(table).values(**values).on_conflict_do_nothing())

    def list_chunks(self):
        return [
            Chunk.model_validate(record)
            for record in self.session.scalars(select(chunks.c.record).order_by(chunks.c.chunk_id))
        ]
