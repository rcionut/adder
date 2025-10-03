from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.logging import get_logger
from app.db.session import session_scope, get_session


def get_settings() -> Settings:
    return Settings()


def db_session() -> Iterator[Session]:
    with session_scope() as s:
        yield s


def logger_dep():
    return get_logger("api")
