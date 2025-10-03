from __future__ import annotations

import uuid
from decimal import Decimal

from app.core.logging import get_logger
from app.core.errors import NotFoundError
from app.db.session import session_scope, init_engine
from app.repositories.tasks import TaskRepository
from app.repositories.schedules import ScheduleRepository
from app.services.schedules import ScheduleService
from app.worker.celery_app import celery_app
from app.core.config import Settings

logger = get_logger(__name__)

# Ensure DB engine in worker process.
init_engine(Settings())


@celery_app.task(name="app.worker.tasks.add_numbers", bind=True)
def add_numbers(self, task_id: str, a_str: str, b_str: str) -> float:
    """Compute A+B and persist transitions/result."""
    with session_scope() as db:  # type: ignore[func-returns-value]
        trepo = TaskRepository(db)  # type: ignore[arg-type]
        try:
            task = trepo.get(uuid.UUID(task_id))
        except NotFoundError:
            logger.error("worker.task.missing", extra={"task_id": task_id})
            return 0.0
        try:
            trepo.mark_running(task)
            res = Decimal(a_str) + Decimal(b_str)
            trepo.mark_success(task, res)
            logger.info("worker.task.success", extra={"task_id": task_id, "result": str(res)})
            return float(res)
        except Exception as exc:  # noqa: BLE001
            trepo.mark_failed(task, str(exc))
            logger.exception("worker.task.failed", extra={"task_id": task_id})
            raise


@celery_app.task(name="app.worker.tasks.scan_due", bind=True)
def scan_due_schedules(self) -> int:
    """Periodic: find due schedules and enqueue tasks."""
    with session_scope() as db:  # type: ignore[func-returns-value]
        ssvc = ScheduleService(ScheduleRepository(db), TaskRepository(db))  # type: ignore[arg-type]
        count = ssvc.enqueue_due()
        logger.info("schedules.scanned", extra={"enqueued": count})
        return count
