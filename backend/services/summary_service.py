import uuid

from sqlalchemy.orm import Session, joinedload

from models.workflow import Workflow
from schemas.summary import (
    AgentActivitySummary,
    DocumentSummary,
    ExtractedFieldSummary,
    ValidationSummary,
    WorkflowSummaryResponse,
)
from services.workflow_service import WorkflowService


class SummaryService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.workflow_service = WorkflowService(db)

    def get_summary(self, workflow_id: uuid.UUID) -> WorkflowSummaryResponse:
        self.workflow_service.get_workflow(workflow_id)

        workflow = (
            self.db.query(Workflow)
            .options(
                joinedload(Workflow.uploaded_documents),
                joinedload(Workflow.extracted_fields),
                joinedload(Workflow.validation_results),
                joinedload(Workflow.agent_activities),
            )
            .filter(Workflow.id == workflow_id)
            .one()
        )

        return WorkflowSummaryResponse(
            workflow_id=workflow.id,
            status=workflow.status,
            confidence_score=workflow.confidence_score,
            automation_result_path=workflow.automation_result_path,
            summary=workflow.summary,
            documents=[
                DocumentSummary(
                    id=doc.id,
                    doc_type=doc.doc_type,
                    file_path=doc.file_path,
                    mime_type=doc.mime_type,
                    extraction_status=doc.extraction_status,
                    created_at=doc.created_at,
                )
                for doc in workflow.uploaded_documents
            ],
            extracted_fields=[
                ExtractedFieldSummary(
                    id=field.id,
                    document_id=field.document_id,
                    fields=field.fields,
                    confidence=field.confidence,
                    created_at=field.created_at,
                )
                for field in workflow.extracted_fields
            ],
            validation_results=[
                ValidationSummary(
                    id=result.id,
                    errors=result.errors,
                    mismatch_flags=result.mismatch_flags,
                    confidence=result.confidence,
                    created_at=result.created_at,
                )
                for result in workflow.validation_results
            ],
            agent_activity=[
                AgentActivitySummary(
                    id=activity.id,
                    agent_name=activity.agent_name,
                    status=activity.status,
                    duration_ms=activity.duration_ms,
                    input_summary=activity.input_summary,
                    output_summary=activity.output_summary,
                    error=activity.error,
                    created_at=activity.created_at,
                )
                for activity in workflow.agent_activities
            ],
            created_at=workflow.created_at,
            updated_at=workflow.updated_at,
        )
