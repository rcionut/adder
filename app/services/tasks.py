from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Optional

from kombu.exceptions import OperationalError as KombuOperationalError

from app.core.errors import BrokerUnavailableError
from app.core.logging import get_logger
from app.db.models import Task
from app.repositories.tasks import TaskRepository
from app.worker.celery_app import celery_app

logger = get_logger(__name__)


class TaskService:
    """Business logic for tasks."""

    def __init__(self, repo: TaskRepository) -> None:
        self._repo = repo

    def submit_addition(self, a: Decimal, b: Decimal, *, idempotency_key: Optional[str], priority: int) -> Task:
        task = self._repo.create(a, b, idempotency_key=idempotency_key, priority=priority)
        try:
            async_result = celery_app.send_task(
                "app.worker.tasks.add_numbers",
                args=[str(task.id), str(a), str(b)],
                priority=priority,
            )
        except KombuOperationalError as exc:
            raise BrokerUnavailableError("Failed to enqueue task.") from exc
        return self._repo.mark_queued(task, async_result.id)

    def get(self, task_id: uuid.UUID) -> Task:
        return self._repo.get(task_id)

    def delete(self, task_id: uuid.UUID) -> None:
        self._repo.delete(task_id)
