"""Build a PostgreSQL connection from environment variables."""

import os
from time import perf_counter

from sqlalchemy import URL, create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker


def database_url():
    value = os.getenv("TRUSTMED_DATABASE_URL") or os.getenv("DATABASE_URL")
    if value:
        try:
            url = make_url(value)
        except Exception:
            raise ValueError("Invalid database URL") from None
        if url.drivername not in {"postgresql", "postgresql+psycopg", "postgres"}:
            raise ValueError("TrustMedAI requires PostgreSQL with psycopg")
        return url.set(drivername="postgresql+psycopg")
    password = os.getenv("TRUSTMED_DB_PASSWORD")
    if not password:
        raise ValueError("Set TRUSTMED_DATABASE_URL or TRUSTMED_DB_PASSWORD")
    return URL.create(
        "postgresql+psycopg",
        username=os.getenv("TRUSTMED_DB_USER", "trustmed"),
        password=password,
        host=os.getenv("TRUSTMED_DB_HOST", "127.0.0.1"),
        port=int(os.getenv("TRUSTMED_DB_PORT", "55432")),
        database=os.getenv("TRUSTMED_DB_NAME", "trustmed"),
    )


def database_engine():
    engine = create_engine(
        database_url(),
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": 5, "options": "-c statement_timeout=15000"},
        pool_timeout=10,
    )
    if os.getenv("TRUSTMED_PROFILE_LATENCY") == "1":
        from trustmed.latency import observe

        @event.listens_for(engine, "before_cursor_execute")
        def start(conn, cursor, statement, parameters, context, executemany):
            context.trustmed_started = perf_counter()

        @event.listens_for(engine, "after_cursor_execute")
        def finish(conn, cursor, statement, parameters, context, executemany):
            observe("postgres.execute", perf_counter() - context.trustmed_started)

    return engine


def session_factory(engine=None):
    return sessionmaker(bind=engine if engine is not None else database_engine())
