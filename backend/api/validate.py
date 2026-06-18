import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from core.deps import parse_workflow_id
from database.session import get_db
from schemas.validate import ValidationResponse
from services.validation_service import ValidationService

router = APIRouter(tags=["validate"])


@router.post("/validate/{workflow_id}")
def validate_workflow(
    workflow_id: uuid.UUID = Depends(parse_workflow_id),
    db: Session = Depends(get_db),
) -> ValidationResponse:
    return ValidationService(db).validate_workflow(workflow_id)
