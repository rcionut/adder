from __future__ import annotations

import uuid
from decimal import Decimal
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class TaskStatusEnum(str, Enum):
    CREATED = "CREATED"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    CANCELED = "CANCELED"
    RETRYING = "RETRYING"


class CreateTaskIn(BaseModel):
    a: Decimal = Field(..., description="Left operand.")
    b: Decimal = Field(..., description="Right operand.")
    idempotency_key: Optional[str] = None
    priority: int = Field(0, ge=0, le=9)


class TaskOut(BaseModel):
    id: uuid.UUID
    a: Decimal
    b: Decimal
    result: Optional[Decimal] = None
    status: TaskStatusEnum
    error: Optional[str] = None
