import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from core.deps import parse_workflow_id
from database.session import get_db
from schemas.extract import ExtractResponse
from services.extraction_service import ExtractionService

router = APIRouter(tags=["extract"])


@router.post("/extract/{workflow_id}", response_model=ExtractResponse)
def extract_fields(
    workflow_id: uuid.UUID = Depends(parse_workflow_id),
    db: Session = Depends(get_db),
) -> ExtractResponse:
    return ExtractionService(db).extract_workflow(workflow_id)
