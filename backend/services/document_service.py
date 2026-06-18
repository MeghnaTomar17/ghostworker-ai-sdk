import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from core.exceptions import AppError
from models.extracted_field import ExtractedField
from models.uploaded_document import UploadedDocument


class DocumentService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add_document(
        self,
        workflow_id: uuid.UUID,
        doc_type: str,
        file_path: str,
        mime_type: str,
    ) -> UploadedDocument:
        existing = (
            self.db.query(UploadedDocument)
            .filter(
                UploadedDocument.workflow_id == workflow_id,
                UploadedDocument.doc_type == doc_type,
            )
            .first()
        )
        if existing:
            self.db.query(ExtractedField).filter(
                ExtractedField.document_id == existing.id
            ).delete(synchronize_session=False)
            existing.file_path = file_path
            existing.mime_type = mime_type
            existing.extraction_status = "pending"
            self.db.flush()
            return existing

        document = UploadedDocument(
            workflow_id=workflow_id,
            doc_type=doc_type,
            file_path=file_path,
            mime_type=mime_type,
            extraction_status="pending",
        )
        self.db.add(document)
        try:
            self.db.flush()
        except IntegrityError as exc:
            self.db.rollback()
            raise AppError(
                "DUPLICATE_DOCUMENT",
                f"Document type '{doc_type}' already uploaded for this workflow.",
                status_code=409,
            ) from exc
        return document

    def list_by_workflow(self, workflow_id: uuid.UUID) -> list[UploadedDocument]:
        return (
            self.db.query(UploadedDocument)
            .filter(UploadedDocument.workflow_id == workflow_id)
            .order_by(UploadedDocument.created_at)
            .all()
        )
