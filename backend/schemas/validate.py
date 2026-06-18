import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field


class ValidationResponse(BaseModel):
    workflow_id: uuid.UUID
    validation_result_id: uuid.UUID
    confidence: Decimal
    errors: list[dict[str, Any]] = Field(default_factory=list)
    mismatch_flags: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
