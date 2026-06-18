import uuid

from fastapi import Path

from core.exceptions import AppError


def parse_uuid(value: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except ValueError as exc:
        raise AppError(
            "INVALID_WORKFLOW_ID",
            "workflow_id must be a valid UUID.",
            status_code=422,
        ) from exc


def parse_workflow_id(workflow_id: str = Path(...)) -> uuid.UUID:
    return parse_uuid(workflow_id)
