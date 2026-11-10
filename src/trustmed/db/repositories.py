"""Map SQL records to the existing application schemas."""

from sqlalchemy import and_, func, select
from sqlalchemy.dialects.postgresql import insert

from trustmed.db import models as db
from trustmed.evaluation.releases import ReleaseQuestion
from trustmed.schemas import Chunk, Document


def import_snapshot(session, prepared):
    """Caller owns the transaction. Re-import exact records; reject conflicting identities."""
    counts = {}
    for table, values in prepared.items():
        count = {"inserted": 0, "existing": 0}
        keys = list(table.primary_key.columns)
        for row in values:
            stmt = (
                insert(table)
                .values(**row)
                .on_conflict_do_nothing(index_elements=keys)
                .returning(keys[0])
            )
            if session.execute(stmt).first() is not None:
                count["inserted"] += 1
                continue
            predicate = and_(*(col == row[col.name] for col in keys))
            current = session.execute(select(table).where(predicate)).mappings().one()
            if any(current[k] != value for k, value in row.items()):
                identity = tuple(row[col.name] for col in keys)
                raise ValueError(f"Conflicting existing record in {table.name}: {identity}")
            count["existing"] += 1
        counts[table.name] = count
    for release in prepared.get(db.corpus_releases, []):
        for table, field in (
            (db.corpus_release_documents, "document_count"),
            (db.corpus_release_chunks, "chunk_count"),
        ):
            actual = session.scalar(
                select(func.count()).select_from(table).where(table.c.release_id == release["id"])
            )
            if actual != release[field]:
                raise ValueError(f"Database release {field} differs from input")
    return counts


class CorpusRepository:
    def __init__(self, session):
        self._session = session

    def _document_query(self):
        d, s = db.documents, db.sources
        return select(d, s.c.name.label("source_name"), s.c.source_type).join(s)

    @staticmethod
    def _document(row, raw=False):
        values = {
            k: row[k]
            for k in (
                "document_id",
                "source_name",
                "source_type",
                "title",
                "url",
                "retrieved_at",
                "published_at",
            )
        }
        return Document(
            **values,
            raw_text=row["raw_text" if raw else "cleaned_text"],
            content_hash=row["original_content_hash" if raw else "cleaned_content_hash"],
            metadata=row["raw_details" if raw else "details"],
        )

    @staticmethod
    def _chunk(row):
        values = {k: row[k] for k in Chunk.model_fields if k != "metadata"}
        metadata = row["details"]
        projected = ("section_title", "word_count", "char_count", "chunking_version")
        if any(row[key] != metadata.get(key) for key in projected):
            raise ValueError(f"Chunk metadata differs from indexed columns: {row['chunk_id']}")
        return Chunk(**values, metadata=metadata)

    def get_document(self, document_id, *, raw=False):
        stmt = self._document_query().where(db.documents.c.document_id == document_id)
        row = self._session.execute(stmt).mappings().one_or_none()
        return self._document(row, raw) if row else None

    def list_documents(self, corpus_release, *, raw=False):
        membership = db.corpus_release_documents
        stmt = (
            self._document_query()
            .join(membership, membership.c.document_id == db.documents.c.document_id)
            .where(membership.c.release_id == corpus_release)
            .order_by(membership.c.ordinal)
        )
        return [self._document(row, raw) for row in self._session.execute(stmt).mappings()]

    def get_chunk(self, chunk_id):
        stmt = select(db.chunks).where(db.chunks.c.chunk_id == chunk_id)
        row = self._session.execute(stmt).mappings().one_or_none()
        return self._chunk(row) if row else None

    def list_chunks(self, corpus_release):
        membership = db.corpus_release_chunks
        stmt = (
            select(db.chunks)
            .join(membership)
            .where(membership.c.release_id == corpus_release)
            .order_by(membership.c.ordinal)
        )
        return [self._chunk(row) for row in self._session.execute(stmt).mappings()]

    def get_corpus_release(self, release_id):
        return (
            self._session.execute(
                select(db.corpus_releases).where(db.corpus_releases.c.id == release_id)
            )
            .mappings()
            .one_or_none()
        )

    def get_evaluation_release(self, version):
        return (
            self._session.execute(
                select(db.evaluation_releases).where(db.evaluation_releases.c.version == version)
            )
            .mappings()
            .one_or_none()
        )

    def get_embedding_artifact(self, release_id, artifact_id=None):
        table = db.embedding_artifacts
        stmt = select(table).where(table.c.corpus_release_id == release_id)
        if artifact_id is not None:
            stmt = stmt.where(table.c.id == artifact_id)
        rows = self._session.execute(stmt.limit(2)).mappings().all()
        if len(rows) > 1:
            raise ValueError("Choose an artifact ID for a release with multiple registrations")
        return rows[0] if rows else None

    def list_evaluation_questions(self, version, *, split=None):
        q, j = db.evaluation_questions, db.evaluation_relevance_judgments
        stmt = select(q).where(q.c.release_version == version).order_by(q.c.ordinal)
        if split is not None:
            stmt = stmt.where(q.c.split == split)
        labels = {}
        for row in self._session.execute(
            select(j).where(j.c.release_version == version).order_by(j.c.ordinal)
        ).mappings():
            labels.setdefault(row["question_id"], []).append(row)
        result = []
        for row in self._session.execute(stmt).mappings():
            fields = (
                "question",
                "dataset",
                "split",
                "source",
                "domain",
                "review_status",
                "judgment_version",
            )
            judged = labels.get(row["question_id"], [])
            result.append(
                ReleaseQuestion(
                    id=row["question_id"],
                    **{key: row[key] for key in fields},
                    relevant_document_ids=[
                        r["document_id"] for r in judged if r["judgment_type"] == "document"
                    ],
                    relevant_sections=[
                        {"document_id": r["document_id"], "section_title": r["section_title"]}
                        for r in judged
                        if r["judgment_type"] == "section"
                    ],
                )
            )
        return result
