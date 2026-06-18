import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from core.exceptions import AppError
from models.extracted_field import ExtractedField
from models.uploaded_document import UploadedDocument
from models.validation_result import ValidationResult
from models.workflow_log import WorkflowLog
from schemas.validate import ValidationResponse
from services.workflow_service import WorkflowService
from validators import aadhaar_validator, pan_validator
from validators.confidence_engine import calculate_confidence
from validators.name_matcher import similarity

LOW_OCR_CONFIDENCE = Decimal("70.00")
NAME_MATCH_THRESHOLD = 0.85


class ValidationService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.workflow_service = WorkflowService(db)

    def validate_workflow(self, workflow_id: uuid.UUID) -> ValidationResponse:
        workflow = self.workflow_service.get_workflow(workflow_id)
        documents = self._documents_by_type(workflow_id)
        extracted = self._extracted_by_doc_type(workflow_id)

        if not documents:
            raise AppError(
                "NO_DOCUMENTS",
                "Upload documents before running validation.",
                status_code=422,
            )

        issues: list[dict[str, Any]] = []
        mismatch_flags: dict[str, Any] = {}

        self._check_extraction_status(documents, extracted, issues)
        self._check_required_fields(extracted, issues)
        self._check_aadhaar(extracted.get("aadhaar"), issues)
        self._check_pan(extracted.get("pan"), issues)
        self._check_names(extracted, issues, mismatch_flags)
        self._check_ocr_confidence(extracted, issues)

        confidence = calculate_confidence(
            issues,
            average_ocr_confidence=self._average_ocr_confidence(extracted),
        )
        validation_result = self._upsert_validation_result(
            workflow_id=workflow_id,
            issues=issues,
            mismatch_flags=mismatch_flags,
            confidence=confidence,
        )

        workflow.confidence_score = confidence
        workflow.status = "completed" if not self._has_error(issues) else "failed"
        self.db.add(
            WorkflowLog(
                workflow_id=workflow_id,
                level="info" if not self._has_error(issues) else "warning",
                message=(
                    f"Validation complete: confidence {confidence}% "
                    f"with {len(issues)} issue(s)."
                ),
                metadata_={"issue_count": len(issues), "confidence": str(confidence)},
            )
        )

        try:
            self.db.commit()
            self.db.refresh(validation_result)
        except Exception:
            self.db.rollback()
            raise

        return ValidationResponse(
            workflow_id=workflow_id,
            validation_result_id=validation_result.id,
            confidence=validation_result.confidence or Decimal("0"),
            errors=validation_result.errors,
            mismatch_flags=validation_result.mismatch_flags,
            created_at=validation_result.created_at,
        )

    def _documents_by_type(self, workflow_id: uuid.UUID) -> dict[str, UploadedDocument]:
        rows = (
            self.db.query(UploadedDocument)
            .filter(UploadedDocument.workflow_id == workflow_id)
            .all()
        )
        return {row.doc_type: row for row in rows}

    def _extracted_by_doc_type(self, workflow_id: uuid.UUID) -> dict[str, ExtractedField]:
        rows = (
            self.db.query(ExtractedField)
            .join(UploadedDocument, ExtractedField.document_id == UploadedDocument.id)
            .filter(ExtractedField.workflow_id == workflow_id)
            .order_by(ExtractedField.created_at.desc())
            .all()
        )
        extracted: dict[str, ExtractedField] = {}
        for row in rows:
            doc_type = row.fields.get("document_type") or row.document.doc_type
            extracted.setdefault(str(doc_type), row)
        return extracted

    def _issue(
        self,
        issues: list[dict[str, Any]],
        *,
        code: str,
        message: str,
        severity: str = "error",
        doc_type: str | None = None,
        field: str | None = None,
    ) -> None:
        issue: dict[str, Any] = {
            "code": code,
            "message": message,
            "severity": severity,
        }
        if doc_type:
            issue["doc_type"] = doc_type
        if field:
            issue["field"] = field
        issues.append(issue)

    def _check_extraction_status(
        self,
        documents: dict[str, UploadedDocument],
        extracted: dict[str, ExtractedField],
        issues: list[dict[str, Any]],
    ) -> None:
        for doc_type, document in documents.items():
            if document.extraction_status != "completed":
                self._issue(
                    issues,
                    code="OCR_NOT_COMPLETED",
                    doc_type=doc_type,
                    message=f"OCR is {document.extraction_status} for {doc_type}.",
                )
            elif doc_type not in extracted:
                self._issue(
                    issues,
                    code="MISSING_EXTRACTION",
                    doc_type=doc_type,
                    message=f"No extracted fields found for {doc_type}.",
                )

    def _check_required_fields(
        self,
        extracted: dict[str, ExtractedField],
        issues: list[dict[str, Any]],
    ) -> None:
        required_fields = {
            "aadhaar": ["name", "dob", "aadhaar_number"],
            "pan": ["name", "dob", "pan_number"],
            "matric_certificate": ["name", "roll_number"],
        }
        for doc_type, fields in required_fields.items():
            row = extracted.get(doc_type)
            if not row:
                continue
            for field in fields:
                if not row.fields.get(field):
                    self._issue(
                        issues,
                        code="MISSING_REQUIRED_FIELD",
                        doc_type=doc_type,
                        field=field,
                        message=f"Missing required field '{field}' in {doc_type}.",
                    )

    def _check_aadhaar(
        self,
        row: ExtractedField | None,
        issues: list[dict[str, Any]],
    ) -> None:
        if not row or not row.fields.get("aadhaar_number"):
            return
        value = str(row.fields.get("aadhaar_number", ""))
        if not aadhaar_validator.has_valid_format(value):
            self._issue(
                issues,
                code="INVALID_AADHAAR_FORMAT",
                doc_type="aadhaar",
                field="aadhaar_number",
                message="Aadhaar number must be 12 digits and cannot start with 0 or 1.",
            )
            return
        if not aadhaar_validator.has_valid_verhoeff_checksum(value):
            self._issue(
                issues,
                code="INVALID_AADHAAR_CHECKSUM",
                doc_type="aadhaar",
                field="aadhaar_number",
                message="Aadhaar number failed Verhoeff checksum validation.",
            )

    def _check_pan(
        self,
        row: ExtractedField | None,
        issues: list[dict[str, Any]],
    ) -> None:
        if not row or not row.fields.get("pan_number"):
            return
        if not pan_validator.has_valid_format(str(row.fields.get("pan_number", ""))):
            self._issue(
                issues,
                code="INVALID_PAN_FORMAT",
                doc_type="pan",
                field="pan_number",
                message="PAN must match five letters, four digits, one letter.",
            )

    def _check_names(
        self,
        extracted: dict[str, ExtractedField],
        issues: list[dict[str, Any]],
        mismatch_flags: dict[str, Any],
    ) -> None:
        names = {
            doc_type: str(row.fields.get("name", ""))
            for doc_type, row in extracted.items()
            if row.fields.get("name")
        }
        doc_types = sorted(names)
        for index, left_type in enumerate(doc_types):
            for right_type in doc_types[index + 1:]:
                score = round(similarity(names[left_type], names[right_type]) * 100, 2)
                key = f"{left_type}_vs_{right_type}"
                mismatch_flags[key] = {
                    "left": names[left_type],
                    "right": names[right_type],
                    "score": score,
                    "matched": score >= NAME_MATCH_THRESHOLD * 100,
                }
                if score < NAME_MATCH_THRESHOLD * 100:
                    self._issue(
                        issues,
                        code="NAME_MISMATCH",
                        message=(
                            f"Name mismatch between {left_type} and {right_type} "
                            f"({score}% similarity)."
                        ),
                    )

    def _check_ocr_confidence(
        self,
        extracted: dict[str, ExtractedField],
        issues: list[dict[str, Any]],
    ) -> None:
        for doc_type, row in extracted.items():
            if row.confidence is not None and row.confidence < LOW_OCR_CONFIDENCE:
                self._issue(
                    issues,
                    code="LOW_OCR_CONFIDENCE",
                    severity="warning",
                    doc_type=doc_type,
                    message=f"OCR confidence is low for {doc_type}: {row.confidence}%.",
                )

    def _average_ocr_confidence(
        self,
        extracted: dict[str, ExtractedField],
    ) -> float | None:
        values = [float(row.confidence) for row in extracted.values() if row.confidence is not None]
        return sum(values) / len(values) if values else None

    def _upsert_validation_result(
        self,
        *,
        workflow_id: uuid.UUID,
        issues: list[dict[str, Any]],
        mismatch_flags: dict[str, Any],
        confidence: Decimal,
    ) -> ValidationResult:
        existing = (
            self.db.query(ValidationResult)
            .filter(ValidationResult.workflow_id == workflow_id)
            .order_by(ValidationResult.created_at.desc())
            .first()
        )
        if existing:
            existing.errors = issues
            existing.mismatch_flags = mismatch_flags
            existing.confidence = confidence
            self.db.flush()
            return existing

        result = ValidationResult(
            workflow_id=workflow_id,
            errors=issues,
            mismatch_flags=mismatch_flags,
            confidence=confidence,
        )
        self.db.add(result)
        self.db.flush()
        return result

    def _has_error(self, issues: list[dict[str, Any]]) -> bool:
        return any(issue.get("severity", "error") == "error" for issue in issues)
