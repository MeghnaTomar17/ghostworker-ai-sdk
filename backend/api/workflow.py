import uuid
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from agents.pipeline import mark_workflow_processing, run_workflow_pipeline
from config.settings import settings
from core.deps import parse_workflow_id
from core.exceptions import AppError
from database.session import get_db
from schemas.workflow import (
    StartWorkflowRequest,
    StartWorkflowResponse,
    WorkflowLogsResponse,
    WorkflowStatusResponse,
)
from services.agent_log_service import AgentLogService
from services.workflow_service import WorkflowService

router = APIRouter(prefix="/workflow", tags=["workflow"])


@router.post("/start", response_model=StartWorkflowResponse)
def start_workflow(
    payload: StartWorkflowRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> StartWorkflowResponse:
    workflow = WorkflowService(db).get_workflow(payload.workflow_id)
    if workflow.status == "processing":
        raise AppError(
            "WORKFLOW_ALREADY_RUNNING",
            "This workflow is already processing.",
            status_code=409,
        )

    mark_workflow_processing(db, workflow)
    background_tasks.add_task(run_workflow_pipeline, workflow.id)
    return StartWorkflowResponse(
        workflow_id=workflow.id,
        status=workflow.status,
        message="Workflow pipeline queued.",
    )


@router.get("/status/{workflow_id}", response_model=WorkflowStatusResponse)
def workflow_status(
    workflow_id: uuid.UUID = Depends(parse_workflow_id),
    db: Session = Depends(get_db),
) -> WorkflowStatusResponse:
    return WorkflowService(db).get_status(workflow_id)


@router.get("/{workflow_id}/logs", response_model=WorkflowLogsResponse)
def workflow_logs(
    workflow_id: uuid.UUID = Depends(parse_workflow_id),
    db: Session = Depends(get_db),
) -> WorkflowLogsResponse:
    return AgentLogService(db).get_logs(workflow_id)


@router.get("/{workflow_id}/screenshot")
def workflow_screenshot(
    workflow_id: uuid.UUID = Depends(parse_workflow_id),
    db: Session = Depends(get_db),
):
    workflow = WorkflowService(db).get_workflow(workflow_id)
    if not workflow.automation_result_path:
        raise AppError(
            "SCREENSHOT_NOT_FOUND",
            "No automation screenshot exists for this workflow yet.",
            status_code=404,
        )

    screenshot_path = Path(workflow.automation_result_path)
    if not screenshot_path.is_absolute():
        screenshot_path = settings.upload_path.parent / screenshot_path
        if not screenshot_path.is_file():
            screenshot_path = settings.upload_path / workflow.automation_result_path

    if not screenshot_path.is_file():
        raise AppError(
            "SCREENSHOT_NOT_FOUND",
            "Screenshot file is missing on disk.",
            status_code=404,
        )

    return FileResponse(
        path=screenshot_path,
        media_type="image/png",
        filename=screenshot_path.name,
    )
