"""PostgreSQL records for mentions, normalized concepts, and supported claims."""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, Table, Text, func

from trustmed.db.base import JSON_META
from trustmed.db.models import Base

meta = Base.metadata

mentions = Table(
    "entity_mentions",
    meta,
    Column("mention_id", Text, primary_key=True),
    Column("chunk_id", ForeignKey("chunks.chunk_id"), nullable=False, index=True),
    Column("text", Text, nullable=False),
    Column("start_char", Integer, nullable=False),
    Column("end_char", Integer, nullable=False),
    Column("raw_label", Text, nullable=False),
    Column("mapped_entity_type", Text),
    Column("extractor", Text, nullable=False),
    Column("version", Text, nullable=False),
)
entities = Table(
    "medical_entities",
    meta,
    Column("entity_id", Text, primary_key=True),
    Column("entity_type", Text, nullable=False),
    Column("canonical_name", Text, nullable=False),
    Column("system", Text, nullable=False),
    Column("terminology_id", Text, nullable=False),
    Column("release", Text, nullable=False),
    Column("details", JSON_META, nullable=False),
)
normalizations = Table(
    "entity_normalizations",
    meta,
    Column("normalization_id", Text, primary_key=True),
    Column("mention_id", ForeignKey("entity_mentions.mention_id"), nullable=False, index=True),
    Column("entity_id", ForeignKey("medical_entities.entity_id")),
    Column("system", Text),
    Column("release", Text),
    Column("normalizer", Text, nullable=False),
    Column("status", Text, nullable=False),
    Column("method", Text),
    Column("details", JSON_META, nullable=False),
    Column("recorded_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
)
claims = Table(
    "medical_claims",
    meta,
    Column("claim_id", Text, primary_key=True),
    Column("subject_id", ForeignKey("medical_entities.entity_id"), nullable=False),
    Column("target_id", ForeignKey("medical_entities.entity_id"), nullable=False),
    Column("relationship", Text, nullable=False),
    Column("chunk_id", ForeignKey("chunks.chunk_id"), nullable=False, index=True),
    Column("start_char", Integer, nullable=False),
    Column("end_char", Integer, nullable=False),
    Column("sentence", Text, nullable=False),
    Column("extractor", Text, nullable=False),
    Column("version", Text, nullable=False),
    Column("polarity", Text, nullable=False),
)
