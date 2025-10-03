from __future__ import annotations

import uuid
from decimal import Decimal
from datetime import datetime
from pydantic import BaseModel


class TaskResultOut(BaseModel):
    id: uuid.UUID
    task_id: uuid.UUID
    value: Decimal
    created_at: datetime
