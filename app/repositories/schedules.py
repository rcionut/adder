from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional, Sequence

from sqlalchemy import and_, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.errors import DatabaseError, NotFoundError
from app.db.models import Schedule, ScheduleKind


class ScheduleRepository:
    """DB access for schedules."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def _commit(self) -> None:
        try:
            self._db.commit()
        except SQLAlchemyError as exc:
            self._db.rollback()
            raise DatabaseError(str(exc)) from exc

    def create_one_off(self, run_at: datetime, a: Decimal, b: Decimal, priority: int) -> Schedule:
        sched = Schedule(kind=ScheduleKind.ONE_OFF, run_at=run_at, a=a, b=b, priority=priority, next_run_at=run_at)
        self._db.add(sched); self._commit(); self._db.refresh(sched); return sched

    def create_cron(self, cron: str, a: Decimal, b: Decimal, priority: int, next_run_at: Optional[datetime]) -> Schedule:
        sched = Schedule(kind=ScheduleKind.CRON, cron=cron, a=a, b=b, priority=priority, next_run_at=next_run_at)
        self._db.add(sched); self._commit(); self._db.refresh(sched); return sched

    def get(self, sched_id: uuid.UUID) -> Schedule:
        sched = self._db.get(Schedule, sched_id)
        if not sched:
            raise NotFoundError("Schedule not found.")
        return sched

    def delete(self, sched_id: uuid.UUID) -> None:
        sched = self.get(sched_id)
        self._db.delete(sched); self._commit()

    def due(self, now: datetime) -> Sequence[Schedule]:
        stmt = select(Schedule).where(and_(Schedule.enabled.is_(True), Schedule.next_run_at <= now))
        return list(self._db.execute(stmt).scalars())

    def mark_enqueued(self, sched: Schedule, next_run_at: Optional[datetime], at: datetime) -> Schedule:
        sched.last_enqueued_at = at
        sched.next_run_at = next_run_at
        self._commit(); self._db.refresh(sched); return sched
