from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from croniter import croniter
from kombu.exceptions import OperationalError as KombuOperationalError

from app.core.errors import BrokerUnavailableError, ValidationError
from app.core.logging import get_logger
from app.repositories.schedules import ScheduleRepository
from app.repositories.tasks import TaskRepository
from app.worker.celery_app import celery_app

logger = get_logger(__name__)


def _next_from_cron(cron: str, base: datetime) -> datetime:
    if not croniter.is_valid(cron):
        raise ValidationError("Invalid cron expression.")
    return croniter(cron, base).get_next(datetime)  # type: ignore[no-any-return]


class ScheduleService:
    """Manage schedules and their execution."""

    def __init__(self, srepo: ScheduleRepository, trepo: TaskRepository) -> None:
        self._srepo = srepo
        self._trepo = trepo

    def create_one_off(self, run_at: datetime, a: Decimal, b: Decimal, priority: int):
        if run_at.tzinfo is None:
            raise ValidationError("run_at must be timezone-aware.")
        return self._srepo.create_one_off(run_at, a, b, priority)

    def create_cron(self, cron: str, a: Decimal, b: Decimal, priority: int, now: Optional[datetime] = None):
        now = now or datetime.now(timezone.utc)
        next_run = _next_from_cron(cron, now)
        return self._srepo.create_cron(cron, a, b, priority, next_run)

    def delete(self, schedule_id):
        self._srepo.delete(schedule_id)

    def enqueue_due(self, now: Optional[datetime] = None) -> int:
        now = now or datetime.now(timezone.utc)
        due = self._srepo.due(now)
        count = 0
        for sched in due:
            task = self._trepo.create(sched.a, sched.b, idempotency_key=None, priority=sched.priority)
            try:
                async_res = celery_app.send_task(
                    "app.worker.tasks.add_numbers",
                    args=[str(task.id), str(sched.a), str(sched.b)],
                    priority=sched.priority,
                )
            except KombuOperationalError as exc:
                raise BrokerUnavailableError("Failed to enqueue scheduled task.") from exc
            self._trepo.mark_queued(task, async_res.id)

            next_run = None
            if sched.cron:
                next_run = _next_from_cron(sched.cron, now)
            self._srepo.mark_enqueued(sched, next_run, now)
            count += 1
        return count
