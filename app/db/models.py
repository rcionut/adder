from __future__ import annotations

import enum
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Enum,
    ForeignKey,
    Numeric,
    String,
    Text,
    TIMESTAMP,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class TaskStatus(str, enum.Enum):
    CREATED = "CREATED"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    CANCELED = "CANCELED"
    RETRYING = "RETRYING"


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    a: Mapped[Decimal] = mapped_column(Numeric(38, 10), nullable=False)
    b: Mapped[Decimal] = mapped_column(Numeric(38, 10), nullable=False)
    result: Mapped[Optional[Decimal]] = mapped_column(Numeric(38, 10))

    status: Mapped[TaskStatus] = mapped_column(
        Enum(TaskStatus), default=TaskStatus.CREATED, nullable=False
    )
    celery_task_id: Mapped[Optional[str]] = mapped_column(String(128))
    idempotency_key: Mapped[Optional[str]] = mapped_column(String(190), unique=True)
    priority: Mapped[int] = mapped_column(default=0)

    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), server_default="NOW()"
    )
    queued_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP(timezone=True))
    started_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP(timezone=True))
    finished_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP(timezone=True))
    error: Mapped[Optional[str]] = mapped_column(Text)

    result_row: Mapped[Optional["TaskResult"]] = relationship(
        back_populates="task", uselist=False, cascade="all, delete-orphan"
    )


class TaskResult(Base):
    __tablename__ = "task_results"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"), unique=True, index=True
    )
    value: Mapped[Decimal] = mapped_column(Numeric(38, 10), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), server_default="NOW()"
    )

    task: Mapped[Task] = relationship(back_populates="result_row")


class ScheduleKind(str, enum.Enum):
    ONE_OFF = "ONE_OFF"
    CRON = "CRON"


class Schedule(Base):
    __tablename__ = "schedules"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    kind: Mapped[ScheduleKind] = mapped_column(Enum(ScheduleKind), nullable=False)
    run_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP(timezone=True))
    cron: Mapped[Optional[str]] = mapped_column(String(128))

    a: Mapped[Decimal] = mapped_column(Numeric(38, 10), nullable=False)
    b: Mapped[Decimal] = mapped_column(Numeric(38, 10), nullable=False)
    priority: Mapped[int] = mapped_column(default=0)

    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_enqueued_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP(timezone=True))
    next_run_at: Mapped[Optional[datetime]] = mapped_column(TIMESTAMP(timezone=True))

    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), server_default="NOW()"
    )

    __table_args__ = (
        CheckConstraint(
            "(kind = 'ONE_OFF' AND run_at IS NOT NULL AND cron IS NULL) OR "
            "(kind = 'CRON' AND cron IS NOT NULL)",
            name="schedule_kind_fields_check",
        ),
        UniqueConstraint("id", name="schedules_id_uk"),
    )
