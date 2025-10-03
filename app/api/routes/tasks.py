from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import db_session
from app.schemas.common import ErrorResponse
from app.schemas.tasks import CreateTaskIn, TaskOut, TaskStatusEnum
from app.repositories.tasks import TaskRepository
from app.services.tasks import TaskService

router = APIRouter(prefix="/tasks", tags=["tasks"])


def svc(db: Session) -> TaskService:
    return TaskService(TaskRepository(db))


@router.post(
    "",
    response_model=TaskOut,
    status_code=status.HTTP_201_CREATED,
    responses={400: {"model": ErrorResponse}, 409: {"model": ErrorResponse}, 503: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
def create_task(payload: CreateTaskIn, db: Session = Depends(db_session)):
    task = svc(db).submit_addition(payload.a, payload.b, idempotency_key=payload.idempotency_key, priority=payload.priority)
    return TaskOut(id=task.id, a=task.a, b=task.b, result=task.result, status=TaskStatusEnum(task.status.value), error=task.error)


@router.get("/{task_id}", response_model=TaskOut, responses={404: {"model": ErrorResponse}})
def get_task(task_id: uuid.UUID, db: Session = Depends(db_session)):
    t = svc(db).get(task_id)
    return TaskOut(id=t.id, a=t.a, b=t.b, result=t.result, status=TaskStatusEnum(t.status.value), error=t.error)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT, responses={404: {"model": ErrorResponse}})
def delete_task(task_id: uuid.UUID, db: Session = Depends(db_session)):
    svc(db).delete(task_id)
    return
