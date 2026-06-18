import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from core.deps import parse_workflow_id
from database.session import get_db
from schemas.summary import WorkflowSummaryResponse
from services.summary_service import SummaryService

router = APIRouter(tags=["summary"])


@router.get("/summary/{workflow_id}", response_model=WorkflowSummaryResponse)
def get_summary(
    workflow_id: uuid.UUID = Depends(parse_workflow_id),
    db: Session = Depends(get_db),
) -> WorkflowSummaryResponse:
    return SummaryService(db).get_summary(workflow_id)
