"""Transactional, conversation-scoped storage."""

from datetime import UTC, datetime, timedelta
from uuid import NAMESPACE_URL, uuid4, uuid5

from sqlalchemy import Column, DateTime, ForeignKey, Integer, Table, Text, delete, func, select
from sqlalchemy.dialects.postgresql import insert

from trustmed.db.base import JSON_META, Base
from trustmed.latency import timed

CONTEXT_BOUNDARY = "CONTEXT_BOUNDARY"
ADMIN_OWNER = str(uuid5(NAMESPACE_URL, "trustmedai:local-admin"))
PREVIEW_OWNER = str(uuid5(NAMESPACE_URL, "trustmedai:preview"))

conversations = Table(
    "conversations",
    Base.metadata,
    Column("conversation_id", Text, primary_key=True),
    Column("owner_id", Text, nullable=False),
    Column("title", Text),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)
messages = Table(
    "conversation_messages",
    Base.metadata,
    Column(
        "conversation_id",
        ForeignKey("conversations.conversation_id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column("sequence", Integer, primary_key=True),
    Column("message_id", Text, nullable=False, unique=True),
    Column("role", Text, nullable=False),
    Column("content", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("display", JSON_META),
    Column("request_key", Text, unique=True),
)
memories = Table(
    "conversation_memories",
    Base.metadata,
    Column(
        "conversation_id",
        ForeignKey("conversations.conversation_id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column("kind", Text, primary_key=True),
    Column(
        "source_message_id",
        ForeignKey("conversation_messages.message_id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("value", JSON_META, nullable=False),
)


class PostgresConversationStore:
    def __init__(
        self,
        factory,
        *,
        owner_id=ADMIN_OWNER,
        max_messages=8,
        max_history_chars=8000,
        retention_days=7,
    ):
        if min(max_messages, max_history_chars, retention_days) < 1:
            raise ValueError("Conversation limits must be positive")
        self.factory = factory
        self.owner_id = owner_id
        self.max_messages = max_messages
        self.max_history_chars = max_history_chars
        self.retention = timedelta(days=retention_days)

    def _owned(self, key):
        return (conversations.c.conversation_id == key) & (
            conversations.c.owner_id == self.owner_id
        )

    def _create(self, session, key, now):
        session.execute(
            conversations.insert().values(
                conversation_id=key,
                owner_id=self.owner_id,
                created_at=now,
                updated_at=now,
            )
        )

    def create_conversation(self):
        key = str(uuid4())
        with self.factory.begin() as session:
            self._create(session, key, datetime.now(UTC))
        return key

    @timed("db.ownership")
    def get_conversation(self, key):
        with self.factory.begin() as session:
            row = (
                session.execute(select(conversations).where(self._owned(key)))
                .mappings()
                .one_or_none()
            )
            return dict(row) if row else None

    def list_conversations(self, limit, offset):
        with self.factory.begin() as session:
            rows = (
                session.execute(
                    select(conversations)
                    .where(conversations.c.owner_id == self.owner_id)
                    .order_by(conversations.c.updated_at.desc(), conversations.c.conversation_id)
                    .limit(limit + 1)
                    .offset(offset)
                )
                .mappings()
                .all()
            )
            return [dict(row) for row in rows[:limit]], len(rows) > limit

    def history(self, key):
        with self.factory.begin() as session:
            row = (
                session.execute(select(conversations).where(self._owned(key)).with_for_update())
                .mappings()
                .one_or_none()
            )
            if row is None:
                raise LookupError("Conversation not found")
            rows = session.execute(
                select(messages)
                .where(messages.c.conversation_id == key)
                .order_by(messages.c.sequence)
            ).mappings()
            return dict(row), [dict(message) for message in rows]

    def rename(self, key, title):
        with self.factory.begin() as session:
            row = (
                session.execute(
                    conversations.update()
                    .where(self._owned(key))
                    .values(title=title)
                    .returning(*conversations.c)
                )
                .mappings()
                .one_or_none()
            )
            if row is None:
                raise LookupError("Conversation not found")
            return dict(row)

    def _request_key(self, request_id):
        return str(uuid5(NAMESPACE_URL, f"trustmedai:{self.owner_id}:{request_id}"))

    @timed("db.replay_check")
    def completed_request(self, request_id):
        with self.factory.begin() as session:
            return session.execute(
                select(messages.c.display)
                .join(conversations)
                .where(
                    conversations.c.owner_id == self.owner_id,
                    messages.c.request_key == self._request_key(request_id),
                )
            ).scalar_one_or_none()

    @timed("db.memory_load")
    def load(self, key):
        with self.factory.begin() as session:
            active = session.execute(
                select(conversations.c.updated_at).where(self._owned(key)).with_for_update()
            ).scalar_one_or_none()
            if active is None:
                raise LookupError("Conversation not found")
            if datetime.now(UTC) - active > self.retention:
                return [], {}
            context = {
                row.kind: row.value
                for row in session.execute(
                    select(memories).where(memories.c.conversation_id == key)
                )
            }
            boundary = context.pop(CONTEXT_BOUNDARY, 0)
            rows = session.execute(
                select(messages)
                .where(messages.c.conversation_id == key, messages.c.sequence > boundary)
                .order_by(messages.c.sequence.desc())
                .limit(self.max_messages)
            ).mappings()
            history, remaining = [], self.max_history_chars
            for row in rows:
                if len(row["content"]) > remaining:
                    break
                history.append(dict(row))
                remaining -= len(row["content"])
            return list(reversed(history)), context

    @staticmethod
    def _reset_context(session, key):
        session.execute(delete(memories).where(memories.c.conversation_id == key))
        boundary = session.execute(
            select(messages.c.sequence, messages.c.message_id)
            .where(messages.c.conversation_id == key)
            .order_by(messages.c.sequence.desc())
            .limit(1)
        ).one_or_none()
        if boundary is not None:
            session.execute(
                memories.insert().values(
                    conversation_id=key,
                    kind=CONTEXT_BOUNDARY,
                    value=boundary.sequence,
                    source_message_id=boundary.message_id,
                )
            )

    @timed("db.persist")
    def save_turn(
        self,
        key,
        query,
        answer,
        context,
        *,
        create=False,
        display=None,
        request_id=None,
        title=None,
    ):
        with self.factory.begin() as session:
            if create:
                self._create(session, key, datetime.now(UTC))
            previous = session.execute(
                select(conversations.c.updated_at).where(self._owned(key)).with_for_update()
            ).scalar_one_or_none()
            if previous is None:
                raise LookupError("Conversation not found")
            latest = (
                session.scalar(
                    select(messages.c.sequence)
                    .where(messages.c.conversation_id == key)
                    .order_by(messages.c.sequence.desc())
                    .limit(1)
                )
                or 0
            )
            now = datetime.now(UTC)
            if now - previous > self.retention:
                self._reset_context(session, key)
            source = str(uuid4())
            for offset, (role, content) in enumerate((("USER", query), ("ASSISTANT", answer)), 1):
                session.execute(
                    messages.insert().values(
                        conversation_id=key,
                        sequence=latest + offset,
                        role=role,
                        content=content,
                        message_id=source if offset == 1 else str(uuid4()),
                        created_at=now,
                        display=display if role == "ASSISTANT" else None,
                        request_key=(
                            self._request_key(request_id)
                            if role == "ASSISTANT" and request_id
                            else None
                        ),
                    )
                )
            for kind, value in context.items():
                if value is None:
                    session.execute(
                        delete(memories).where(
                            memories.c.conversation_id == key, memories.c.kind == kind
                        )
                    )
                    continue
                statement = insert(memories).values(
                    conversation_id=key, kind=kind, value=value, source_message_id=source
                )
                session.execute(
                    statement.on_conflict_do_update(
                        index_elements=[memories.c.conversation_id, memories.c.kind],
                        set_={"value": value, "source_message_id": source},
                    )
                )
            session.execute(
                conversations.update()
                .where(self._owned(key))
                .values(
                    updated_at=now,
                    title=(
                        func.coalesce(conversations.c.title, title)
                        if latest == 0 and title
                        else conversations.c.title
                    ),
                )
            )

    def clear_memory(self, key):
        with self.factory.begin() as session:
            session.execute(
                select(conversations.c.conversation_id).where(self._owned(key)).with_for_update()
            ).scalar_one()
            self._reset_context(session, key)

    def delete_conversation(self, key):
        with self.factory.begin() as session:
            deleted = session.execute(delete(conversations).where(self._owned(key))).rowcount
            if not deleted:
                raise LookupError("Conversation not found")
