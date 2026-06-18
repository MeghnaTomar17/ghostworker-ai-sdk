import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field


class DocumentSummary(BaseModel):
    id: uuid.UUID
    doc_type: str
    file_path: str
    mime_type: str
    extraction_status: str
    created_at: datetime


class ExtractedFieldSummary(BaseModel):
    id: uuid.UUID
    document_id: uuid.UUID
    fields: dict[str, Any]
    confidence: Decimal | None = None
    created_at: datetime


class ValidationSummary(BaseModel):
    id: uuid.UUID
    errors: list[Any]
    mismatch_flags: dict[str, Any]
    confidence: Decimal | None = None
    created_at: datetime


class AgentActivitySummary(BaseModel):
    id: uuid.UUID
    agent_name: str
    status: str
    duration_ms: int | None = None
    input_summary: str | None = None
    output_summary: str | None = None
    error: str | None = None
    created_at: datetime


class WorkflowSummaryResponse(BaseModel):
    workflow_id: uuid.UUID
    status: str
    confidence_score: Decimal | None = None
    automation_result_path: str | None = None
    summary: dict[str, Any] | None = None
    documents: list[DocumentSummary] = Field(default_factory=list)
    extracted_fields: list[ExtractedFieldSummary] = Field(default_factory=list)
    validation_results: list[ValidationSummary] = Field(default_factory=list)
    agent_activity: list[AgentActivitySummary] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
