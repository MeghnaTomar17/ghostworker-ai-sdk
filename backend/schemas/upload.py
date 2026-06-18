import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    workflow_id: uuid.UUID
    document_id: uuid.UUID
    doc_type: str
    file_path: str
    mime_type: str
    extraction_status: str
    created_at: datetime
