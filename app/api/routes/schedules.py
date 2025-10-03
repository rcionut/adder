from __future__ import annotations

import uuid
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import db_session
from app.repositories.schedules import ScheduleRepository
from app.repositories.tasks import TaskRepository
from app.schemas.common import ErrorResponse
from app.schemas.schedules import ScheduleCreateIn, ScheduleOut, ScheduleKindEnum
from app.services.schedules import ScheduleService

router = APIRouter(prefix="/schedules", tags=["schedules"])


def svc(db: Session) -> ScheduleService:
    return ScheduleService(ScheduleRepository(db), TaskRepository(db))


@router.post("", response_model=ScheduleOut, status_code=status.HTTP_201_CREATED, responses={400: {"model": ErrorResponse}})
def create_schedule(payload: ScheduleCreateIn, db: Session = Depends(db_session)):
    service = svc(db)
    if payload.kind == ScheduleKindEnum.ONE_OFF:
        sched = service.create_one_off(payload.run_at, payload.a, payload.b, payload.priority)  # type: ignore[arg-type]
    else:
        sched = service.create_cron(payload.cron or "", payload.a, payload.b, payload.priority)
    return ScheduleOut(
        id=sched.id, kind=ScheduleKindEnum(sched.kind.value), a=sched.a, b=sched.b, priority=sched.priority,
        enabled=sched.enabled, run_at=sched.run_at, cron=sched.cron,
        last_enqueued_at=sched.last_enqueued_at, next_run_at=sched.next_run_at
    )


@router.delete("/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT, responses={404: {"model": ErrorResponse}})
def delete_schedule(schedule_id: uuid.UUID, db: Session = Depends(db_session)):
    svc(db).delete(schedule_id); return
