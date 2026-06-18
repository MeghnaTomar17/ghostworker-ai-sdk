import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from core.exceptions import AppError
from models.agent_activity import AgentActivity
from models.extracted_field import ExtractedField
from models.uploaded_document import UploadedDocument
from models.validation_result import ValidationResult
from models.workflow import Workflow
from models.workflow_log import WorkflowLog
from schemas.workflow import WorkflowStatusResponse


class WorkflowService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_workflow(self, user_id: uuid.UUID | None = None) -> Workflow:
        workflow = Workflow(user_id=user_id, status="pending")
        self.db.add(workflow)
        self.db.flush()
        return workflow

    def get_workflow(self, workflow_id: uuid.UUID) -> Workflow:
        workflow = self.db.get(Workflow, workflow_id)
        if workflow is None:
            raise AppError(
                "WORKFLOW_NOT_FOUND",
                f"Workflow {workflow_id} does not exist.",
                status_code=404,
            )
        return workflow

    def get_status(self, workflow_id: uuid.UUID) -> WorkflowStatusResponse:
        workflow = self.get_workflow(workflow_id)

        def _count(model, column):
            return self.db.scalar(
                select(func.count()).select_from(model).where(column == workflow_id)
            ) or 0

        return WorkflowStatusResponse(
            workflow_id=workflow.id,
            status=workflow.status,
            confidence_score=workflow.confidence_score,
            automation_result_path=workflow.automation_result_path,
            document_count=_count(UploadedDocument, UploadedDocument.workflow_id),
            extracted_field_count=_count(ExtractedField, ExtractedField.workflow_id),
            validation_result_count=_count(
                ValidationResult, ValidationResult.workflow_id
            ),
            agent_activity_count=_count(AgentActivity, AgentActivity.workflow_id),
            log_count=_count(WorkflowLog, WorkflowLog.workflow_id),
            created_at=workflow.created_at,
            updated_at=workflow.updated_at,
        )
