"""Add conversation-scoped history and derived context."""

from alembic import op
from trustmed.db.conversation import conversations, memories, messages

revision = "0004_conversation"
down_revision = "0003_experience"
branch_labels = None
depends_on = None


def upgrade():
    for table in (conversations, messages, memories):
        table.create(op.get_bind())


def downgrade():
    for table in (memories, messages, conversations):
        table.drop(op.get_bind())
