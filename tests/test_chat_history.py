import os
from argparse import Namespace
from pathlib import Path
from threading import RLock, Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

import pytest
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from alembic import command
from scripts.serve_voyager_chat import VoyagerChat
from trustmed.db.chat_history import conversation_title, validated_title
from trustmed.db.conversation import PostgresConversationStore
from trustmed.local_chat import ChatRequest, LocalChatServer, handler_for
from trustmed.terminology.curated import CuratedTerminology

TERMS = CuratedTerminology(Path("configs/terminology_demo.yaml"))


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("What is type 2 diabetes?", "Type 2 Diabetes"),
        ("What are metformin's side effects?", "Metformin Side Effects"),
        ("How does an A1C test work?", "Understanding A1C"),
        ("What is high blood pressure?", "High Blood Pressure"),
        ("What causes prediabetes?", "Prediabetes Causes"),
        ("What are some really strange words here?", "Some Really Strange"),
    ],
)
def test_deterministic_titles(question, expected):
    assert validated_title(conversation_title(question, TERMS)) == expected
    with pytest.raises(ValueError):
        validated_title("One two three four")


@pytest.fixture
def history_store():
    url = os.getenv("TRUSTMED_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Requires PostgreSQL for isolated history migration and ownership tests")
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as connection, connection.begin():
            schema = "test_history_" + uuid4().hex
            connection.execute(text(f"CREATE SCHEMA {schema}"))
            connection.execute(text(f"SET LOCAL search_path TO {schema}"))
            config = Config("alembic.ini", attributes={"connection": connection})
            command.upgrade(config, "0004_conversation")
            connection.execute(text("INSERT INTO conversations VALUES ('legacy', now())"))
            connection.execute(
                text("""
                INSERT INTO conversation_messages VALUES ('legacy', 1, 'old', 'USER', 'old', now())
            """)
            )
            connection.execute(
                text("""
                INSERT INTO conversation_memories VALUES ('legacy', 'ACTIVE_TOPIC', 'old', '[]')
            """)
            )
            with pytest.raises(RuntimeError, match="Legacy chat data"):
                command.upgrade(config, "head")
            assert connection.execute(text("SELECT count(*) FROM conversations")).scalar_one() == 1
            config.cmd_opts = Namespace(x=["purge_legacy_conversations=1"])
            command.upgrade(config, "head")
            for table in ("conversation_memories", "conversation_messages", "conversations"):
                assert connection.execute(text(f"SELECT count(*) FROM {table}")).scalar_one() == 0
            sessions = sessionmaker(bind=connection, join_transaction_mode="create_savepoint")
            yield PostgresConversationStore(sessions), config
            connection.rollback()
    finally:
        engine.dispose()


def test_completed_turn_replay_and_owner_isolation(history_store, monkeypatch):
    store, config = history_store
    chat = VoyagerChat.__new__(VoyagerChat)
    chat.conversations, chat.history_token, chat.lock, chat.terms = store, "test", RLock(), TERMS
    invoked = []
    evidence = {"citation": "P1", "url": "https://example.test", "text": "Anecdote fixture"}
    score = {"status": "CALIBRATED", "score_0_10": 8.1}
    policy = {"score_version": "v2", "overall_score": 10, "patient_share": 1}

    def generate(request, pending, *, trace=None):
        key = (
            str(request.conversation_id)
            if request.conversation_id
            else pending.create_conversation()
        )
        invoked.append(key)
        history, context = pending.load(key)
        query = request.messages[-1].content
        if query == "Interrupted":
            pending.save_turn(key, query, "Incomplete", {})
            yield {"type": "error", "error": "Interrupted"}
            return
        if history:
            assert context["ACTIVE_TOPIC"] == ["Metformin"]
        pending.save_turn(key, query, "Verified [P1]", {"ACTIVE_TOPIC": ["Metformin"]})
        yield {
            "type": "done",
            "answer": "Verified [P1]",
            "conversation_id": key,
            "evidence": [evidence],
            "trust_score": score,
            "trust_score_v2": policy,
            "limitations": ["Separate anecdote"],
        }

    monkeypatch.setattr(chat, "_stream", generate)

    def request(question, key=None, request_id=None):
        return ChatRequest(
            messages=[{"role": "user", "content": question}],
            conversation_id=key,
            request_id=request_id or uuid4(),
        )

    assert list(chat.stream(request("Interrupted")))[-1]["type"] == "error"
    assert store.list_conversations(10, 0) == ([], False)
    initial = request("What is metformin used for?")
    stream = chat.stream(initial)
    assert next(stream)["type"] == "evidence"
    stream.close()
    assert len(invoked) == 1 and store.list_conversations(10, 0) == ([], False)
    response = list(chat.stream(initial))[-1]
    key = response["conversation_id"]
    assert list(chat.stream(initial))[-1] == response
    assert len(invoked) == 2
    assert (
        list(chat.stream(request("Different question", key, initial.request_id)))[-1]["type"]
        == "error"
    )
    assert (
        list(chat.stream(request("Does it have side effects?", key)))[-1]["conversation_id"] == key
    )
    summary, rows = store.history(key)
    assert summary["title"] == "Metformin"
    assert [row["role"] for row in rows] == ["USER", "ASSISTANT"] * 2
    assert rows[1]["display"]["event"]["evidence"] == [evidence]
    assert rows[1]["display"]["event"]["trust_score"] == score
    assert rows[1]["display"]["event"]["trust_score_v2"] == policy
    assert rows[1]["display"]["event"]["limitations"] == ["Separate anecdote"]
    assert store.rename(key, "Metformin Follow Ups")["conversation_id"] == key
    other = PostgresConversationStore(store.factory, owner_id=str(uuid4()))
    other_key = other.create_conversation()
    assert other.get_conversation(key) is None
    assert other.completed_request(str(initial.request_id)) is None
    assert store.get_conversation(other_key) is None
    for call in (other.history, other.delete_conversation, other.load):
        with pytest.raises(LookupError):
            call(key)
    repeated = store.create_conversation()
    assert store.list_conversations(1, 0)[0][0]["conversation_id"] == repeated
    assert store.list_conversations(1, 0)[1]
    assert store.load(repeated) == ([], {})
    command.upgrade(config, "head")
    assert store.history(key)[0]["title"] == "Metformin Follow Ups"
    store.delete_conversation(key)
    assert store.completed_request(str(initial.request_id)) is None
    with pytest.raises(LookupError):
        store.load(key)


def test_private_history_http_requires_admin_even_for_known_uuid():
    class Chat:
        history_token = "test-token"

    key = str(uuid4())
    with LocalChatServer(("127.0.0.1", 0), handler_for(Chat())) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            base = f"http://127.0.0.1:{server.server_port}"
            for method, route in [
                ("GET", "/conversations"),
                ("GET", f"/conversations/{key}"),
                ("POST", "/chat"),
                ("PATCH", f"/conversations/{key}"),
                ("DELETE", f"/conversations/{key}"),
            ]:
                for headers in ({}, {"X-TrustMed-Local-Admin": "test-token", "Origin": "null"}):
                    with pytest.raises(HTTPError) as error:
                        urlopen(Request(base + route, method=method, headers=headers), timeout=5)
                    assert error.value.code == 403
        finally:
            server.shutdown()
