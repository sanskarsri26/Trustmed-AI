"""Add canonical entity and relationship provenance tables."""

from alembic import op

revision = "0002_knowledge"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
CREATE TABLE entity_mentions (
	mention_id TEXT NOT NULL,
	chunk_id TEXT NOT NULL,
	text TEXT NOT NULL,
	start_char INTEGER NOT NULL,
	end_char INTEGER NOT NULL,
	raw_label TEXT NOT NULL,
	mapped_entity_type TEXT,
	extractor TEXT NOT NULL,
	version TEXT NOT NULL,
	CONSTRAINT pk_entity_mentions PRIMARY KEY (mention_id),
	CONSTRAINT fk_entity_mentions_chunk_id_chunks FOREIGN KEY(chunk_id)
        REFERENCES chunks (chunk_id)
)
    """)
    op.execute("""
CREATE INDEX ix_entity_mentions_chunk_id ON entity_mentions (chunk_id)
    """)
    op.execute("""
CREATE TABLE medical_entities (
	entity_id TEXT NOT NULL,
	entity_type TEXT NOT NULL,
	canonical_name TEXT NOT NULL,
	system TEXT NOT NULL,
	terminology_id TEXT NOT NULL,
	release TEXT NOT NULL,
	details JSONB NOT NULL,
	CONSTRAINT pk_medical_entities PRIMARY KEY (entity_id)
)
    """)
    op.execute("""
CREATE TABLE entity_normalizations (
	normalization_id TEXT NOT NULL,
	mention_id TEXT NOT NULL,
	entity_id TEXT,
	system TEXT,
	release TEXT,
	normalizer TEXT NOT NULL,
	status TEXT NOT NULL,
	method TEXT,
	details JSONB NOT NULL,
	recorded_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
	CONSTRAINT pk_entity_normalizations PRIMARY KEY (normalization_id),
	CONSTRAINT fk_entity_normalizations_mention_id_entity_mentions FOREIGN KEY(mention_id)
        REFERENCES entity_mentions (mention_id),
	CONSTRAINT fk_entity_normalizations_entity_id_medical_entities FOREIGN KEY(entity_id)
        REFERENCES medical_entities (entity_id)
)
    """)
    op.execute("""
CREATE INDEX ix_entity_normalizations_mention_id ON entity_normalizations (mention_id)
    """)
    op.execute("""
CREATE TABLE medical_claims (
	claim_id TEXT NOT NULL,
	subject_id TEXT NOT NULL,
	target_id TEXT NOT NULL,
	relationship TEXT NOT NULL,
	chunk_id TEXT NOT NULL,
	start_char INTEGER NOT NULL,
	end_char INTEGER NOT NULL,
	sentence TEXT NOT NULL,
	extractor TEXT NOT NULL,
	version TEXT NOT NULL,
	polarity TEXT NOT NULL,
	CONSTRAINT pk_medical_claims PRIMARY KEY (claim_id),
	CONSTRAINT fk_medical_claims_subject_id_medical_entities FOREIGN KEY(subject_id)
        REFERENCES medical_entities (entity_id),
	CONSTRAINT fk_medical_claims_target_id_medical_entities FOREIGN KEY(target_id)
        REFERENCES medical_entities (entity_id),
	CONSTRAINT fk_medical_claims_chunk_id_chunks FOREIGN KEY(chunk_id)
        REFERENCES chunks (chunk_id)
)
    """)
    op.execute("""
CREATE INDEX ix_medical_claims_chunk_id ON medical_claims (chunk_id)
    """)


def downgrade():
    op.drop_table("medical_claims")
    op.drop_table("entity_normalizations")
    op.drop_table("medical_entities")
    op.drop_table("entity_mentions")
