from __future__ import annotations

import uuid
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import db_session
from app.repositories.tasks import TaskRepository
from app.schemas.results import TaskResultOut

router = APIRouter(prefix="/results", tags=["results"])


@router.get("/by-task/{task_id}", response_model=TaskResultOut)
def get_result(task_id: uuid.UUID, db: Session = Depends(db_session)):
    repo = TaskRepository(db)
    r = repo.get_result(task_id)
    return TaskResultOut(id=r.id, task_id=r.task_id, value=r.value, created_at=r.created_at)
