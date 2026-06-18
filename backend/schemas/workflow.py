import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class WorkflowStatusResponse(BaseModel):
    workflow_id: uuid.UUID
    status: str
    confidence_score: Decimal | None = None
    automation_result_path: str | None = None
    document_count: int = 0
    extracted_field_count: int = 0
    validation_result_count: int = 0
    agent_activity_count: int = 0
    log_count: int = 0
    created_at: datetime
    updated_at: datetime


class WorkflowLogEntry(BaseModel):
    id: uuid.UUID
    source: str = Field(description="workflow_log or agent_activity")
    level: str | None = None
    agent_name: str | None = None
    status: str | None = None
    message: str | None = None
    input_summary: str | None = None
    output_summary: str | None = None
    error: str | None = None
    duration_ms: int | None = None
    metadata: dict | None = None
    created_at: datetime


class WorkflowLogsResponse(BaseModel):
    workflow_id: uuid.UUID
    entries: list[WorkflowLogEntry]


class StartWorkflowRequest(BaseModel):
    workflow_id: uuid.UUID


class StartWorkflowResponse(BaseModel):
    workflow_id: uuid.UUID
    status: str
    message: str
