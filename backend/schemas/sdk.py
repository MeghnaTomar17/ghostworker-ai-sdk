from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


DecisionAction = Literal["wait", "extract", "validate", "autofill", "escalate"]


class SDKInitRequest(BaseModel):
    api_key: str = Field(min_length=1)
    company_id: str = Field(min_length=1, max_length=128)
    workflow_type: str = Field(default="generic", max_length=64)
    backend_url: str | None = None
    current_page: str | None = None
    context: dict[str, Any] = Field(default_factory=dict)


class SDKDecision(BaseModel):
    action: DecisionAction
    confidence: int
    reason: str
    fields: dict[str, Any] = Field(default_factory=dict)


class SDKSessionResponse(BaseModel):
    session_id: uuid.UUID
    company_id: str
    workflow_type: str
    current_page: str | None
    status: str
    friction_level: str
    completion_percent: int
    context: dict[str, Any]
    decision: SDKDecision
    created_at: datetime
    updated_at: datetime


class SDKEventRequest(BaseModel):
    session_id: uuid.UUID
    event_type: str = Field(min_length=1, max_length=64)
    metadata: dict[str, Any] = Field(default_factory=dict)


class SDKSessionUpdateRequest(BaseModel):
    session_id: uuid.UUID
    current_page: str | None = None
    status: str | None = None
    completion_percent: int | None = Field(default=None, ge=0, le=100)
    context: dict[str, Any] = Field(default_factory=dict)


class SDKDomStateRequest(BaseModel):
    session_id: uuid.UUID
    url: str | None = None
    title: str | None = None
    active_form: str | None = None
    fields: dict[str, Any] = Field(default_factory=dict)
    errors: list[str] = Field(default_factory=list)
    completion_percent: int | None = Field(default=None, ge=0, le=100)


class SDKEventResponse(BaseModel):
    event_id: uuid.UUID
    session_id: uuid.UUID
    event_type: str
    decision: SDKDecision
    created_at: datetime


class SDKSessionListItem(BaseModel):
    session_id: uuid.UUID
    company_id: str
    workflow_type: str
    current_page: str | None
    status: str
    friction_level: str
    completion_percent: int
    context: dict[str, Any]
    updated_at: datetime


class SDKTimelineEvent(BaseModel):
    id: uuid.UUID
    event_type: str
    metadata: dict[str, Any]
    created_at: datetime


class SDKSessionsResponse(BaseModel):
    sessions: list[SDKSessionListItem]


class SDKTimelineResponse(BaseModel):
    session_id: uuid.UUID
    events: list[SDKTimelineEvent]
