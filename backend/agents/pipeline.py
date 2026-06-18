import logging
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy.orm import Session

from automation.form_handler import run_form_automation
from database.session import SessionLocal
from models.workflow import Workflow
from models.workflow_log import WorkflowLog
from services.agent_log_service import AgentLogService
from services.extraction_service import ExtractionService
from services.validation_service import ValidationService
from services.workflow_service import WorkflowService

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PipelineStep:
    agent_name: str
    input_summary: str
    handler: Callable[[], str]


class WorkflowPipeline:
    """Sequential Phase 6 agent pipeline backed by committed PostgreSQL rows."""

    def __init__(self, db: Session, workflow_id: uuid.UUID) -> None:
        self.db = db
        self.workflow_id = workflow_id
        self.workflow_service = WorkflowService(db)
        self.agent_logs = AgentLogService(db)

    def run(self) -> None:
        workflow = self.workflow_service.get_workflow(self.workflow_id)
        workflow.status = "processing"
        self.db.add(
            WorkflowLog(
                workflow_id=self.workflow_id,
                level="info",
                message="Workflow pipeline started.",
                metadata_={"phase": 6},
            )
        )
        self.db.commit()

        for step in self._steps():
            self._run_step(step)

        self._finish_workflow()

    def _steps(self) -> list[PipelineStep]:
        return [
            PipelineStep(
                "OCR Agent",
                "Run PaddleOCR extraction for uploaded documents.",
                self._run_ocr_agent,
            ),
            PipelineStep(
                "Validation Agent",
                "Run deterministic document validators.",
                self._run_validation_agent,
            ),
            PipelineStep(
                "Form Agent",
                "Prepare form automation handoff.",
                self._run_form_agent,
            ),
            PipelineStep(
                "Communication Agent",
                "Prepare customer communication handoff.",
                self._run_communication_agent,
            ),
            PipelineStep(
                "Summary Agent",
                "Finalize the current workflow state.",
                self._run_summary_agent,
            ),
        ]

    def _run_step(self, step: PipelineStep) -> None:
        activity = self.agent_logs.start_agent(
            self.workflow_id,
            agent_name=step.agent_name,
            input_summary=step.input_summary,
        )
        self.db.commit()

        started_at = time.perf_counter()
        try:
            output_summary = step.handler()
            duration_ms = self._elapsed_ms(started_at)
            self.agent_logs.complete_agent(
                activity,
                output_summary=output_summary,
                duration_ms=duration_ms,
            )
            self.db.commit()
        except Exception as exc:
            self.db.rollback()
            logger.exception("%s failed for workflow %s", step.agent_name, self.workflow_id)
            activity = self.db.merge(activity)
            self.agent_logs.fail_agent(
                activity,
                error=str(exc),
                duration_ms=self._elapsed_ms(started_at),
            )
            workflow = self.workflow_service.get_workflow(self.workflow_id)
            workflow.status = "failed"
            self.db.commit()
            raise

    def _run_ocr_agent(self) -> str:
        result = ExtractionService(self.db).extract_workflow(self.workflow_id)
        return (
            f"OCR processed {result.documents_processed} document(s): "
            f"{result.documents_succeeded} completed, {result.documents_failed} failed."
        )

    def _run_validation_agent(self) -> str:
        result = ValidationService(self.db).validate_workflow(self.workflow_id)
        return (
            f"Validation confidence {result.confidence}% with "
            f"{len(result.errors)} issue(s)."
        )

    def _run_form_agent(self) -> str:
        result = run_form_automation(self.db, self.workflow_id)
        status = "completed" if result.success else "captured failure state"
        return (
            f"Playwright automation {status}: {result.message} "
            f"Screenshot saved to {result.screenshot_path}."
        )

    def _run_communication_agent(self) -> str:
        workflow = self.workflow_service.get_workflow(self.workflow_id)
        if workflow.status == "failed":
            return "Failure communication handoff recorded; Gemini output begins in Phase 10."
        return "Approval communication handoff recorded; Gemini output begins in Phase 10."

    def _run_summary_agent(self) -> str:
        workflow = self.workflow_service.get_workflow(self.workflow_id)
        if workflow.summary is None:
            workflow.summary = {}
        workflow.summary = {
            **workflow.summary,
            "phase_6_pipeline": {
                "status": workflow.status,
                "message": "CrewAI orchestration audit trail recorded.",
            },
        }
        self.db.flush()
        return "Workflow summary handoff recorded."

    def _finish_workflow(self) -> None:
        workflow = self.workflow_service.get_workflow(self.workflow_id)
        if workflow.status == "processing":
            workflow.status = "completed"
        self.db.add(
            WorkflowLog(
                workflow_id=self.workflow_id,
                level="info",
                message=f"Workflow pipeline finished with status {workflow.status}.",
                metadata_={"status": workflow.status},
            )
        )
        self.db.commit()

    def _elapsed_ms(self, started_at: float) -> int:
        return int((time.perf_counter() - started_at) * 1000)


def run_workflow_pipeline(workflow_id: uuid.UUID) -> None:
    db = SessionLocal()
    try:
        WorkflowPipeline(db, workflow_id).run()
    except Exception:
        logger.exception("Workflow pipeline crashed for %s", workflow_id)
    finally:
        db.close()


def mark_workflow_processing(db: Session, workflow: Workflow) -> None:
    workflow.status = "processing"
    db.add(
        WorkflowLog(
            workflow_id=workflow.id,
            level="info",
            message="Workflow pipeline queued.",
            metadata_={"phase": 6},
        )
    )
    db.commit()
