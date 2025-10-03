from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, DatabaseError, NotFoundError
from app.db.models import Task, TaskResult, TaskStatus


class TaskRepository:
    """DB access for Task and TaskResult."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def _commit(self) -> None:
        try:
            self._db.commit()
        except SQLAlchemyError as exc:
            self._db.rollback()
            raise DatabaseError(str(exc)) from exc

    def create(self, a: Decimal, b: Decimal, *, idempotency_key: Optional[str], priority: int) -> Task:
        if idempotency_key:
            stmt = select(Task).where(Task.idempotency_key == idempotency_key)
            if self._db.execute(stmt).scalar_one_or_none():
                raise ConflictError("Task already exists for this idempotency key.")
        task = Task(a=a, b=b, idempotency_key=idempotency_key, priority=priority)
        self._db.add(task)
        self._commit()
        self._db.refresh(task)
        return task

    def get(self, task_id: uuid.UUID) -> Task:
        task = self._db.get(Task, task_id)
        if not task:
            raise NotFoundError("Task not found.")
        return task

    def delete(self, task_id: uuid.UUID) -> None:
        task = self.get(task_id)
        self._db.delete(task)
        self._commit()

    def mark_queued(self, task: Task, celery_task_id: str) -> Task:
        task.status = TaskStatus.QUEUED
        task.queued_at = datetime.now(timezone.utc)
        task.celery_task_id = celery_task_id
        self._commit(); self._db.refresh(task); return task

    def mark_running(self, task: Task) -> Task:
        task.status = TaskStatus.RUNNING
        task.started_at = datetime.now(timezone.utc)
        self._commit(); self._db.refresh(task); return task

    def mark_success(self, task: Task, result: Decimal) -> Task:
        task.result = result
        task.status = TaskStatus.SUCCESS
        task.finished_at = datetime.now(timezone.utc)
        self._db.add(TaskResult(task_id=task.id, value=result))
        self._commit(); self._db.refresh(task); return task

    def mark_failed(self, task: Task, error: str) -> Task:
        task.status = TaskStatus.FAILED
        task.error = error
        task.finished_at = datetime.now(timezone.utc)
        self._commit(); self._db.refresh(task); return task

    def cancel(self, task: Task) -> Task:
        task.status = TaskStatus.CANCELED
        task.finished_at = datetime.now(timezone.utc)
        self._commit(); self._db.refresh(task); return task

    def get_result(self, task_id: uuid.UUID) -> TaskResult:
        stmt = select(TaskResult).where(TaskResult.task_id == task_id)
        row = self._db.execute(stmt).scalar_one_or_none()
        if not row:
            raise NotFoundError("Task result not found.")
        return row
