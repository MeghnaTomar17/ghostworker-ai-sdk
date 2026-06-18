from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from database.session import get_db
from schemas.sdk import (
    SDKDomStateRequest,
    SDKEventRequest,
    SDKEventResponse,
    SDKInitRequest,
    SDKSessionResponse,
    SDKSessionsResponse,
    SDKSessionUpdateRequest,
    SDKTimelineResponse,
)
from services.sdk_service import SDKService

router = APIRouter(prefix="/sdk", tags=["sdk"])


@router.post("/init", response_model=SDKSessionResponse)
def init_sdk(payload: SDKInitRequest, db: Session = Depends(get_db)) -> SDKSessionResponse:
    return SDKService(db).init_session(
        api_key=payload.api_key,
        company_id=payload.company_id,
        workflow_type=payload.workflow_type,
        current_page=payload.current_page,
        context=payload.context,
    )


@router.post("/events", response_model=SDKEventResponse)
def ingest_event(payload: SDKEventRequest, db: Session = Depends(get_db)) -> SDKEventResponse:
    return SDKService(db).ingest_event(payload)


@router.post("/session/update", response_model=SDKSessionResponse)
def update_session(payload: SDKSessionUpdateRequest, db: Session = Depends(get_db)) -> SDKSessionResponse:
    return SDKService(db).update_session(payload)


@router.post("/dom-state", response_model=SDKEventResponse)
def capture_dom_state(payload: SDKDomStateRequest, db: Session = Depends(get_db)) -> SDKEventResponse:
    return SDKService(db).capture_dom_state(payload)


@router.get("/sessions", response_model=SDKSessionsResponse)
def list_sessions(
    company_id: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> SDKSessionsResponse:
    return SDKSessionsResponse(sessions=SDKService(db).list_sessions(company_id=company_id, limit=limit))


@router.get("/sessions/{session_id}/timeline", response_model=SDKTimelineResponse)
def session_timeline(
    session_id: uuid.UUID,
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> SDKTimelineResponse:
    return SDKTimelineResponse(session_id=session_id, events=SDKService(db).timeline(session_id, limit))
