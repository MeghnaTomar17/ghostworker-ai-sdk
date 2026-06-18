import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from config.settings import settings
from core.constants import ALLOWED_DOC_TYPES, ALLOWED_MIME_TYPES
from core.exceptions import AppError
from core.deps import parse_uuid
from database.session import get_db
from schemas.upload import UploadResponse
from services.document_service import DocumentService
from services.workflow_service import WorkflowService
from utils.file_validation import (
    validate_file_size,
    validate_magic_bytes,
    validate_mime_type,
)

router = APIRouter(prefix="/upload", tags=["upload"])


@router.post("", response_model=UploadResponse)
async def upload_document(
    db: Session = Depends(get_db),
    file: UploadFile = File(...),
    doc_type: str = Form(...),
    workflow_id: str | None = Form(default=None),
    pdf_password: str | None = Form(default=None),
) -> UploadResponse:
    doc_type_normalized = doc_type.strip().lower()
    if doc_type_normalized not in ALLOWED_DOC_TYPES:
        raise AppError(
            "INVALID_DOC_TYPE",
            "doc_type must be one of: aadhaar, pan, matric_certificate.",
            status_code=422,
        )

    workflow_service = WorkflowService(db)
    document_service = DocumentService(db)

    workflow_uuid: uuid.UUID | None = None
    if workflow_id:
        workflow_uuid = parse_uuid(workflow_id)
        workflow = workflow_service.get_workflow(workflow_uuid)
    else:
        workflow = workflow_service.create_workflow()
        workflow_uuid = workflow.id

    content = await file.read()
    validate_file_size(len(content), settings.max_file_size_bytes)
    mime = validate_mime_type(file.content_type)
    validate_magic_bytes(content, mime)

    extension = ALLOWED_MIME_TYPES[mime]
    filename = f"{doc_type_normalized}_{uuid.uuid4().hex}.{extension}"
    relative_path = f"{workflow_uuid}/{filename}"
    destination: Path = settings.upload_path / str(workflow_uuid) / filename
    destination.parent.mkdir(parents=True, exist_ok=True)

    password_path = destination.with_suffix(destination.suffix + ".password")
    try:
        destination.write_bytes(content)
        if mime == "application/pdf" and pdf_password and pdf_password.strip():
            password_path.write_text(pdf_password.strip(), encoding="utf-8")
        document = document_service.add_document(
            workflow_id=workflow_uuid,
            doc_type=doc_type_normalized,
            file_path=relative_path,
            mime_type=mime,
        )
        db.commit()
        db.refresh(document)
    except Exception:
        db.rollback()
        if destination.exists():
            destination.unlink(missing_ok=True)
        if password_path.exists():
            password_path.unlink(missing_ok=True)
        raise

    return UploadResponse(
        workflow_id=workflow_uuid,
        document_id=document.id,
        doc_type=document.doc_type,
        file_path=document.file_path,
        mime_type=document.mime_type,
        extraction_status=document.extraction_status,
        created_at=document.created_at,
    )
