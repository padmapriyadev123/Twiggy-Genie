"""SQLAlchemy database setup supporting PostgreSQL (production) and SQLite (local/test)."""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from backend.app.config import get_settings


class Base(DeclarativeBase):
    pass


def _build_engine(database_url: str):
    is_sqlite = database_url.startswith("sqlite")
    connect_args = {"check_same_thread": False} if is_sqlite else {}
    engine_kwargs = {"pool_pre_ping": True, "future": True, "connect_args": connect_args}
    if not is_sqlite:
        engine_kwargs.update({"pool_size": 5, "max_overflow": 10})
    eng = create_engine(database_url, **engine_kwargs)

    if is_sqlite:
        @event.listens_for(eng, "connect")
        def _enable_sqlite_fks(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return eng


settings = get_settings()
engine = _build_engine(settings.database_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(target_engine=None) -> None:
    # Ensure models are imported before metadata creation
    from backend.app import models  # noqa: F401

    Base.metadata.create_all(bind=target_engine or engine)
