"""Add private, owner-scoped history and remove legacy chat data once."""

import logging

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import context, op

revision = "0005_chat_history"
down_revision = "0004_conversation"
branch_labels = None
depends_on = None

TABLES = ("conversation_memories", "conversation_messages", "conversations")


def clear_legacy_history():
    connection = op.get_bind()
    connection.exec_driver_sql("LOCK TABLE " + ", ".join(TABLES) + " IN ACCESS EXCLUSIVE MODE")
    dependencies = connection.exec_driver_sql("""
        SELECT conrelid::regclass::text, confrelid::regclass::text, confdeltype::text
        FROM pg_constraint WHERE contype = 'f' AND confrelid IN (
            'conversations'::regclass, 'conversation_messages'::regclass,
            'conversation_memories'::regclass
        )
    """).all()
    expected = {
        ("conversation_memories", "conversation_messages", "c"),
        ("conversation_messages", "conversations", "c"),
        ("conversation_memories", "conversations", "c"),
    }
    if set(dependencies) != expected:
        raise RuntimeError("Unexpected conversation foreign keys. Legacy cleanup was stopped.")
    counts = {
        table: connection.exec_driver_sql(f"SELECT count(*) FROM {table}").scalar_one()
        for table in TABLES
    }
    logging.getLogger("alembic.runtime.migration").info("Legacy conversation rows: %s", counts)
    if any(counts.values()):
        if context.get_x_argument(as_dictionary=True).get("purge_legacy_conversations") != "1":
            raise RuntimeError(
                "Legacy chat data exists. Use -x purge_legacy_conversations=1 to proceed."
            )
        for table in TABLES:
            connection.exec_driver_sql(f"DELETE FROM {table}")
        logging.getLogger("alembic.runtime.migration").info(
            "Deleted legacy conversation rows: %s", counts
        )


def upgrade():
    if context.is_offline_mode():
        op.execute("LOCK TABLE " + ", ".join(TABLES) + " IN ACCESS EXCLUSIVE MODE")
        nonempty = " OR ".join(f"EXISTS (SELECT 1 FROM {table})" for table in TABLES)
        op.execute(f"""
            DO $history$ BEGIN
                IF {nonempty} THEN
                    RAISE EXCEPTION 'Legacy history exists. Run the authorized migration online.';
                END IF;
            END $history$
        """)
    else:
        clear_legacy_history()
    op.add_column("conversations", sa.Column("owner_id", sa.Text(), nullable=False))
    op.add_column("conversations", sa.Column("title", sa.Text(), nullable=True))
    op.add_column(
        "conversations", sa.Column("created_at", sa.DateTime(timezone=True), nullable=False)
    )
    op.create_index(
        "ix_conversations_owner_activity",
        "conversations",
        ["owner_id", "updated_at", "conversation_id"],
    )
    op.add_column("conversation_messages", sa.Column("display", JSONB(), nullable=True))
    op.add_column("conversation_messages", sa.Column("request_key", sa.Text(), nullable=True))
    op.create_unique_constraint(
        "uq_conversation_messages_request_key", "conversation_messages", ["request_key"]
    )


def downgrade():
    op.drop_constraint(
        "uq_conversation_messages_request_key", "conversation_messages", type_="unique"
    )
    op.drop_column("conversation_messages", "request_key")
    op.drop_column("conversation_messages", "display")
    op.drop_index("ix_conversations_owner_activity", table_name="conversations")
    for column in ("created_at", "title", "owner_id"):
        op.drop_column("conversations", column)
