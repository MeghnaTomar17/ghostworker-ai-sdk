import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field


class ExtractedFieldsData(BaseModel):
    """Structured fields stored in extracted_fields.fields JSONB."""

    document_type: str
    document_title: str = ""
    name: str = ""
    mother_name: str = ""
    father_name: str = ""
    relationship_name: str = ""
    dob: str = ""
    gender: str = ""
    address: str = ""
    aadhaar_number: str = ""
    pan_number: str = ""
    enrollment_number: str = ""
    mobile_number: str = ""
    income: str = ""
    roll_number: str = ""
    school_name: str = ""
    board_name: str = ""
    passing_year: str = ""
    percentage: str = ""
    marks_obtained: str = ""
    total_marks: str = ""
    marks_summary: str = ""
    grade: str = ""
    result: str = ""
    registration_number: str = ""
    subject_results: list[dict[str, str]] = Field(default_factory=list)
    date_of_issue: str = ""
    verification_status: str = ""
    signed_by: str = ""


class ExtractedDocumentResult(BaseModel):
    document_id: uuid.UUID
    doc_type: str
    extraction_status: str
    extracted_field_id: uuid.UUID | None = None
    fields: dict[str, Any] = Field(default_factory=dict)
    raw_text: str | None = None
    confidence: Decimal | None = None
    error: str | None = None


class ExtractResponse(BaseModel):
    workflow_id: uuid.UUID
    documents_processed: int
    documents_succeeded: int
    documents_failed: int
    results: list[ExtractedDocumentResult] = Field(default_factory=list)
    created_at: datetime | None = None



