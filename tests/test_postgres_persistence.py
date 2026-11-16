"""Database-independent verification plus an opt-in PostgreSQL transaction test."""

import io
import json
import os
from pathlib import Path
from uuid import uuid4

import pytest

pytest.importorskip("sqlalchemy")
pytest.importorskip("alembic")

from alembic.config import Config  # noqa: E402
from sqlalchemy import create_engine, inspect, text  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402

from alembic import command  # noqa: E402
from trustmed.db import models as db  # noqa: E402
from trustmed.db.import_options import parser_for_import  # noqa: E402
from trustmed.db.importer import prepare_import  # noqa: E402
from trustmed.db.loading import load_saved_dense, load_verified_chunks  # noqa: E402
from trustmed.db.repositories import CorpusRepository, import_snapshot  # noqa: E402
from trustmed.db.session import database_url  # noqa: E402
from trustmed.evaluation.benchmark_agent import fingerprint  # noqa: E402
from trustmed.evaluation.releases import freeze_release  # noqa: E402
from trustmed.ingestion.medlineplus import content_hash  # noqa: E402
from trustmed.retrieval.batch_embeddings import file_hash, write_embeddings  # noqa: E402
from trustmed.retrieval.config import DenseConfig  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def jsonl(path, rows):
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


@pytest.fixture
def snapshot(tmp_path):
    raw, cleaned, chunks, ledger, summary, preflight = (
        tmp_path / name for name in ("raw", "cleaned", "chunks", "ledger", "summary", "preflight")
    )
    body = "Blood glucose and kidney tests."
    doc = {
        "document_id": "d1",
        "source_name": "MedlinePlus",
        "source_type": "authoritative_medical",
        "title": "Fixture",
        "url": "https://medlineplus.gov/test.html",
        "raw_text": body,
        "content_hash": content_hash(body),
        "published_at": None,
        "retrieved_at": "2026-11-09T00:00:00Z",
        "metadata": {},
    }
    jsonl(raw, [doc])
    normalized = {
        **doc,
        "metadata": {
            "cleanup": {
                "version": "test-clean",
                "original_content_hash": doc["content_hash"],
                "cleaned_content_hash": doc["content_hash"],
            }
        },
    }
    jsonl(cleaned, [normalized])
    chunk = {k: v for k, v in doc.items() if k not in ("raw_text", "content_hash", "metadata")}
    chunk.update(
        chunk_id="c1",
        text=body,
        chunk_index=0,
        metadata={
            "section_title": "Testing",
            "word_count": len(body.split()),
            "char_count": len(body),
            "original_document_content_hash": doc["content_hash"],
            "parent_document_content_hash": doc["content_hash"],
        },
    )
    jsonl(chunks, [chunk])
    jsonl(ledger, [{**doc, "included": True}])
    summary.write_text(json.dumps({"documents_sha256": file_hash(raw)}))
    preflight.write_text(json.dumps({"leakage": {"corpus_sha256": fingerprint([normalized])}}))
    eval_path = tmp_path / "eval"
    eval_path.mkdir()
    for split in ("dev", "validation", "test"):
        jsonl(
            eval_path / f"{split}.jsonl",
            [
                dict(
                    id=split,
                    question=f"{split} question?",
                    dataset="curated",
                    split=split,
                    source="fixture",
                    domain="lab",
                    review_status="pending",
                    judgment_version="1",
                    relevant_document_ids=["d1"] if split == "dev" else [],
                )
            ],
        )
    freeze_release(eval_path, "v1")
    out = tmp_path / "vectors"
    write_embeddings(
        chunks, out, lambda texts: [[1, 2] for _ in texts], model="fixture", revision="pinned"
    )
    args = parser_for_import("test").parse_args(
        [
            "--release-id",
            "test-release",
            "--raw",
            str(raw),
            "--documents",
            str(cleaned),
            "--chunks",
            str(chunks),
            "--manifest",
            str(ledger),
            "--summary",
            str(summary),
            "--preflight",
            str(preflight),
            "--evaluation",
            str(eval_path),
            "--embeddings",
            str(out),
        ]
    )
    return args, DenseConfig(model_name="fixture", revision="pinned")


def test_prepare_snapshot_preserves_ids_order_review_and_external_vectors(snapshot):
    args, config = snapshot
    prepared = prepare_import(args, config)
    assert prepared[db.chunks][0]["chunk_id"] == "c1"
    assert prepared[db.corpus_release_chunks][0]["ordinal"] == 0
    assert prepared[db.corpus_releases][0]["chunk_file_hash"] == file_hash(args.chunks)
    assert prepared[db.embedding_artifacts][0]["dimension"] == 2
    assert "vectors" not in prepared[db.embedding_artifacts][0]
    assert len(prepared[db.evaluation_questions]) == 3
    assert all(q["review_status"] == "pending" for q in prepared[db.evaluation_questions])
    assert len(prepared[db.evaluation_relevance_judgments]) == 1


def test_bad_fingerprint_rejected_before_sql(snapshot):
    args, config = snapshot
    args.chunks.write_bytes(args.chunks.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="SHA-256"):
        prepare_import(args, config)


def test_duplicate_documents_rejected(snapshot):
    args, config = snapshot
    args.raw.write_bytes(args.raw.read_bytes() * 2)
    with pytest.raises(ValueError, match="Duplicate document_id"):
        prepare_import(args, config)


def test_database_url_precedence_and_credentials(monkeypatch):
    for key in ("DATABASE_URL", "TRUSTMED_DATABASE_URL", "TRUSTMED_DB_PASSWORD"):
        monkeypatch.delenv(key, raising=False)
    with pytest.raises(ValueError, match="TRUSTMED_DB_PASSWORD"):
        database_url()
    monkeypatch.setenv("TRUSTMED_DB_PASSWORD", "mock@password/encoding")
    assert database_url().password == "mock@password/encoding"
    monkeypatch.setenv("DATABASE_URL", "postgresql://other:mock@localhost/override")
    assert database_url().database == "override"
    monkeypatch.setenv("TRUSTMED_DATABASE_URL", "sqlite:///wrong")
    with pytest.raises(ValueError, match="PostgreSQL"):
        database_url()


def test_offline_migration_ddl(monkeypatch):
    monkeypatch.setenv("TRUSTMED_DATABASE_URL", "postgresql+psycopg://test:mock@localhost/test")
    output = io.StringIO()
    cfg = Config(str(ROOT / "alembic.ini"), output_buffer=output)
    command.upgrade(cfg, "head", sql=True)
    sql = output.getvalue()
    for table in db.meta.tables:
        assert f"CREATE TABLE {table} (" in sql
    assert "JSONB" in sql and "FOREIGN KEY" in sql
    assert "CREATE EXTENSION" not in sql
    output.seek(0)
    output.truncate()
    command.downgrade(cfg, "0001_initial:base", sql=True)
    assert "DROP TABLE documents" in output.getvalue()


def test_live_migration_backfill_parity_and_downgrade(snapshot):
    url = os.getenv("TRUSTMED_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set TRUSTMED_TEST_DATABASE_URL for a live PostgreSQL integration check")
    args, config = snapshot
    prepared = prepare_import(args, config)
    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as connection, connection.begin() as tx:
            schema = "trustmed_test_" + uuid4().hex
            connection.execute(text(f"CREATE SCHEMA {schema}"))
            connection.execute(text(f"SET LOCAL search_path TO {schema}"))
            cfg = Config(str(ROOT / "alembic.ini"), attributes={"connection": connection})
            command.upgrade(cfg, "head")
            command.upgrade(cfg, "head")
            from trustmed.db.conversation import PostgresConversationStore

            store = PostgresConversationStore(
                sessionmaker(bind=connection, join_transaction_mode="create_savepoint"),
                max_messages=2,
            )
            first, second = store.create_conversation(), store.create_conversation()
            store.save_turn(first, "Question", "Answer", {"ACTIVE_TOPIC": ["Metformin"]})
            store.save_turn(first, "Follow-up", "New answer", {"ACTIVE_TOPIC": ["A1C"]})
            history, context = store.load(first)
            assert [row["sequence"] for row in history] == [3, 4]
            assert [row["role"] for row in history] == ["USER", "ASSISTANT"]
            assert context == {"ACTIVE_TOPIC": ["A1C"]}
            assert store.load(second) == ([], {})
            store.clear_memory(first)
            assert store.load(first) == ([], {})
            store.save_turn(first, "After reset", "New context", {"ACTIVE_TOPIC": ["Metformin"]})
            post_reset, context = store.load(first)
            assert [row["sequence"] for row in post_reset] == [5, 6]
            assert context == {"ACTIVE_TOPIC": ["Metformin"]}
            store.delete_conversation(first)
            assert store.get_conversation(first) is None
            with Session(connection, join_transaction_mode="create_savepoint") as session:
                from trustmed.db.experience import ExperienceRepository
                from trustmed.preprocessing.chunking import chunk_document
                from trustmed.schemas.common import SourceType

                assert import_snapshot(session, prepared)["chunks"]["inserted"] == 1
                assert import_snapshot(session, prepared)["chunks"]["existing"] == 1
                repo = CorpusRepository(session)
                clinical = repo.get_document("d1", raw=True)
                experience = clinical.model_copy(
                    update={
                        "document_id": "fixture-experience",
                        "source_type": SourceType.PATIENT_EXPERIENCE,
                    }
                )
                experience_chunks = chunk_document(experience)
                experience_repo = ExperienceRepository(session)
                for _ in range(2):
                    experience_repo.import_snapshot([experience], experience_chunks)
                assert experience_repo.list_chunks() == experience_chunks
                assert repo.get_document(experience.document_id) is None
                chunks, release = load_verified_chunks(repo, args.release_id)
                assert chunks[0].metadata["section_title"] == "Testing"
                assert repo.get_chunk("c1") == chunks[0]
                assert repo.get_document("d1") == repo.list_documents(args.release_id)[0]
                assert (
                    repo.list_evaluation_questions("v1", split="test")[0].review_status == "pending"
                )
                dense = load_saved_dense(repo, args.release_id, None, config)
                assert dense.chunks == chunks
                assert release["chunk_file_hash"] == file_hash(args.chunks)
                session.commit()
            with Session(connection, join_transaction_mode="create_savepoint") as session:
                changed = {db.chunks: [{**prepared[db.chunks][0], "text": "Changed"}]}
                with pytest.raises(ValueError, match="Conflicting"):
                    import_snapshot(session, changed)
                session.rollback()
                assert CorpusRepository(session).get_chunk("c1") == chunks[0]
            command.downgrade(cfg, "base")
            assert not set(db.meta.tables) & set(inspect(connection).get_table_names(schema=schema))
            tx.rollback()
    finally:
        engine.dispose()
