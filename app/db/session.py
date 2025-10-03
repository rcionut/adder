from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from app.core.config import Settings

_engine = None
_SessionLocal: sessionmaker[Session] | None = None


def init_engine(settings: Settings) -> None:
    global _engine, _SessionLocal
    if _engine is not None:
        return
    _engine = create_engine(settings.database_url, future=True)
    _SessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False)


def get_session() -> Session:
    if _SessionLocal is None:
        raise RuntimeError("DB engine not initialized. Call init_engine first.")
    return _SessionLocal()


@contextmanager
def session_scope() -> Iterator[Session]:
    session = get_session()
    try:
        yield session
    finally:
        session.close()
