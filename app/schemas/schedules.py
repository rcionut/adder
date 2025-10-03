from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ScheduleKindEnum(str, Enum):
    ONE_OFF = "ONE_OFF"
    CRON = "CRON"


class ScheduleCreateIn(BaseModel):
    kind: ScheduleKindEnum
    a: Decimal
    b: Decimal
    priority: int = Field(0, ge=0, le=9)
    run_at: Optional[datetime] = None
    cron: Optional[str] = None


class ScheduleOut(BaseModel):
    id: uuid.UUID
    kind: ScheduleKindEnum
    a: Decimal
    b: Decimal
    priority: int
    enabled: bool
    run_at: Optional[datetime] = None
    cron: Optional[str] = None
    last_enqueued_at: Optional[datetime] = None
    next_run_at: Optional[datetime] = None
