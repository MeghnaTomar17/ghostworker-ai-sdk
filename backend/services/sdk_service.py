from __future__ import annotations

import hashlib
import uuid
from typing import Any

from sqlalchemy import desc
from sqlalchemy.orm import Session

from core.exceptions import AppError
from decision.engine import DecisionEngine
from models.sdk_event import SDKEvent
from models.sdk_session import SDKSession
from schemas.sdk import (
    SDKDecision,
    SDKDomStateRequest,
    SDKEventRequest,
    SDKEventResponse,
    SDKSessionListItem,
    SDKSessionResponse,
    SDKSessionUpdateRequest,
    SDKTimelineEvent,
)


class SDKService:
    def __init__(self, db: Session):
        self.db = db
        self.engine = DecisionEngine()

    def init_session(
        self,
        *,
        api_key: str,
        company_id: str,
        workflow_type: str,
        current_page: str | None,
        context: dict[str, Any],
    ) -> SDKSessionResponse:
        api_key_hash = hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:64]
        session = SDKSession(
            api_key_hash=api_key_hash,
            company_id=company_id,
            workflow_type=workflow_type,
            current_page=current_page,
            context=context,
            completion_percent=self._completion_from_context(context),
            friction_level=self._friction_level(context),
        )
        self.db.add(session)
        self.db.flush()
        self._add_event(session.id, "sdk_initialized", {"current_page": current_page, "workflow_type": workflow_type})
        self.db.commit()
        self.db.refresh(session)
        return self._session_response(session)

    def ingest_event(self, payload: SDKEventRequest) -> SDKEventResponse:
        session = self.get_session(payload.session_id)
        session.context = self._merge_context(session.context, payload.metadata)
        session.friction_level = self._friction_level(session.context)
        session.completion_percent = self._completion_from_context(session.context)
        event = self._add_event(session.id, payload.event_type, payload.metadata)
        self.db.commit()
        self.db.refresh(event)
        return self._event_response(session, event)

    def update_session(self, payload: SDKSessionUpdateRequest) -> SDKSessionResponse:
        session = self.get_session(payload.session_id)
        if payload.current_page is not None:
            session.current_page = payload.current_page
        if payload.status is not None:
            session.status = payload.status
        session.context = self._merge_context(session.context, payload.context)
        session.completion_percent = payload.completion_percent or self._completion_from_context(session.context)
        session.friction_level = self._friction_level(session.context)
        self._add_event(session.id, "session_updated", payload.context)
        self.db.commit()
        self.db.refresh(session)
        return self._session_response(session)

    def capture_dom_state(self, payload: SDKDomStateRequest) -> SDKEventResponse:
        session = self.get_session(payload.session_id)
        metadata = payload.model_dump(exclude={"session_id"}, exclude_none=True)
        session.current_page = payload.url or session.current_page
        session.context = self._merge_context(
            session.context,
            {
                "current_url": payload.url,
                "page_title": payload.title,
                "active_form": payload.active_form,
                "fields": payload.fields,
                "error_count": len(payload.errors),
                "completion_percent": payload.completion_percent,
            },
        )
        session.completion_percent = payload.completion_percent or self._completion_from_context(session.context)
        session.friction_level = self._friction_level(session.context)
        event = self._add_event(session.id, "dom_state", metadata)
        self.db.commit()
        self.db.refresh(event)
        return self._event_response(session, event)

    def list_sessions(self, company_id: str | None = None, limit: int = 20) -> list[SDKSessionListItem]:
        query = self.db.query(SDKSession)
        if company_id:
            query = query.filter(SDKSession.company_id == company_id)
        sessions = query.order_by(desc(SDKSession.updated_at)).limit(limit).all()
        return [self._session_item(session) for session in sessions]

    def timeline(self, session_id: uuid.UUID, limit: int = 50) -> list[SDKTimelineEvent]:
        self.get_session(session_id)
        events = (
            self.db.query(SDKEvent)
            .filter(SDKEvent.session_id == session_id)
            .order_by(desc(SDKEvent.created_at))
            .limit(limit)
            .all()
        )
        return [
            SDKTimelineEvent(
                id=event.id,
                event_type=event.event_type,
                metadata=event.metadata_ or {},
                created_at=event.created_at,
            )
            for event in reversed(events)
        ]

    def get_session(self, session_id: uuid.UUID) -> SDKSession:
        session = self.db.get(SDKSession, session_id)
        if not session:
            raise AppError("SDK_SESSION_NOT_FOUND", "SDK session was not found.", status_code=404)
        return session

    def _add_event(self, session_id: uuid.UUID, event_type: str, metadata: dict[str, Any]) -> SDKEvent:
        event = SDKEvent(session_id=session_id, event_type=event_type, metadata_=metadata or {})
        self.db.add(event)
        self.db.flush()
        return event

    def _event_response(self, session: SDKSession, event: SDKEvent) -> SDKEventResponse:
        return SDKEventResponse(
            event_id=event.id,
            session_id=session.id,
            event_type=event.event_type,
            decision=self.engine.decide(session.context or {}),
            created_at=event.created_at,
        )

    def _session_response(self, session: SDKSession) -> SDKSessionResponse:
        return SDKSessionResponse(
            session_id=session.id,
            company_id=session.company_id,
            workflow_type=session.workflow_type,
            current_page=session.current_page,
            status=session.status,
            friction_level=session.friction_level,
            completion_percent=session.completion_percent,
            context=session.context or {},
            decision=self.engine.decide(session.context or {}),
            created_at=session.created_at,
            updated_at=session.updated_at,
        )

    def _session_item(self, session: SDKSession) -> SDKSessionListItem:
        return SDKSessionListItem(
            session_id=session.id,
            company_id=session.company_id,
            workflow_type=session.workflow_type,
            current_page=session.current_page,
            status=session.status,
            friction_level=session.friction_level,
            completion_percent=session.completion_percent,
            context=session.context or {},
            updated_at=session.updated_at,
        )

    def _merge_context(self, current: dict[str, Any] | None, updates: dict[str, Any]) -> dict[str, Any]:
        merged = dict(current or {})
        for key, value in updates.items():
            if value is not None:
                merged[key] = value
        return merged

    def _completion_from_context(self, context: dict[str, Any]) -> int:
        value = context.get("form_completion") or context.get("completion_percent") or 0
        try:
            return max(0, min(100, int(value)))
        except (TypeError, ValueError):
            return 0

    def _friction_level(self, context: dict[str, Any]) -> str:
        error_count = int(context.get("error_count") or 0)
        stuck_duration = int(context.get("stuck_duration") or 0)
        rage_clicks = int(context.get("rage_clicks") or 0)
        if error_count >= 3 or stuck_duration >= 45 or rage_clicks >= 3:
            return "high"
        if error_count >= 1 or stuck_duration >= 25 or rage_clicks >= 1:
            return "medium"
        return "low"
