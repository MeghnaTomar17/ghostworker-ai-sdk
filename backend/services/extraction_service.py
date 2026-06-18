import logging
import uuid
from decimal import Decimal
from sqlalchemy.orm import Session

from config.settings import settings
from core.exceptions import AppError
from models.extracted_field import ExtractedField
from models.uploaded_document import UploadedDocument
from models.workflow_log import WorkflowLog
from ocr.ocr_engine import run_ocr_on_pages
from ocr.parser import parse_document
from ocr.preprocess import load_page_arrays
from schemas.extract import ExtractedDocumentResult, ExtractResponse
from services.document_service import DocumentService
from services.workflow_service import WorkflowService

logger = logging.getLogger(__name__)


class ExtractionService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.workflow_service = WorkflowService(db)
        self.document_service = DocumentService(db)

    def extract_workflow(self, workflow_id: uuid.UUID) -> ExtractResponse:
        self.workflow_service.get_workflow(workflow_id)
        documents = self.document_service.list_by_workflow(workflow_id)

        if not documents:
            raise AppError(
                "NO_DOCUMENTS",
                "Upload at least one document before running OCR extraction.",
                status_code=422,
            )

        results: list[ExtractedDocumentResult] = []
        succeeded = 0
        failed = 0

        for document in documents:
            result = self._extract_document(document)
            results.append(result)
            if result.extraction_status == "completed":
                succeeded += 1
            else:
                failed += 1

        try:
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        return ExtractResponse(
            workflow_id=workflow_id,
            documents_processed=len(documents),
            documents_succeeded=succeeded,
            documents_failed=failed,
            results=results,
        )

    def _extract_document(self, document: UploadedDocument) -> ExtractedDocumentResult:
        absolute_path = settings.upload_path / document.file_path

        if not absolute_path.is_file():
            return self._mark_failed(
                document,
                f"File not found on disk: {document.file_path}",
            )

        try:
            pages = load_page_arrays(
                absolute_path,
                document.mime_type,
                pdf_password=self._get_pdf_password(absolute_path),
            )
            ocr_result = run_ocr_on_pages(pages)
            parsed = parse_document(document.doc_type, ocr_result.raw_text)
            fields = parsed.model_dump()
            if document.doc_type == "pan":
                fields["address"] = ""

            confidence = Decimal(str(round(ocr_result.confidence, 2)))
            extracted_field = self._upsert_extracted_field(
                document=document,
                fields=fields,
                raw_text=ocr_result.raw_text,
                confidence=confidence,
            )
            document.extraction_status = "completed"
            self.db.flush()

            return ExtractedDocumentResult(
                document_id=document.id,
                doc_type=document.doc_type,
                extraction_status="completed",
                extracted_field_id=extracted_field.id,
                fields=fields,
                raw_text=ocr_result.raw_text,
                confidence=confidence,
            )
        except Exception as exc:
            logger.exception(
                "OCR failed for document %s (%s)",
                document.id,
                document.doc_type,
            )
            return self._mark_failed(document, str(exc))

    def _get_pdf_password(self, file_path) -> str | None:
        password_path = file_path.with_suffix(file_path.suffix + ".password")
        if not password_path.is_file():
            return None
        return password_path.read_text(encoding="utf-8").strip() or None

    def _upsert_extracted_field(
        self,
        *,
        document: UploadedDocument,
        fields: dict,
        raw_text: str,
        confidence: Decimal,
    ) -> ExtractedField:
        existing = (
            self.db.query(ExtractedField)
            .filter(ExtractedField.document_id == document.id)
            .order_by(ExtractedField.created_at.desc())
            .first()
        )

        if existing:
            existing.fields = fields
            existing.raw_text = raw_text
            existing.confidence = confidence
            self.db.flush()
            return existing

        extracted_field = ExtractedField(
            document_id=document.id,
            workflow_id=document.workflow_id,
            fields=fields,
            raw_text=raw_text,
            confidence=confidence,
        )
        self.db.add(extracted_field)
        self.db.flush()
        return extracted_field

    def _mark_failed(
        self,
        document: UploadedDocument,
        message: str,
    ) -> ExtractedDocumentResult:
        document.extraction_status = "failed"
        (
            self.db.query(ExtractedField)
            .filter(ExtractedField.document_id == document.id)
            .delete(synchronize_session=False)
        )
        self.db.add(
            WorkflowLog(
                workflow_id=document.workflow_id,
                level="error",
                message=f"OCR failed for {document.doc_type}: {message}",
                metadata_={
                    "document_id": str(document.id),
                    "doc_type": document.doc_type,
                    "file_path": document.file_path,
                },
            )
        )
        self.db.flush()

        return ExtractedDocumentResult(
            document_id=document.id,
            doc_type=document.doc_type,
            extraction_status="failed",
            error=message,
        )

