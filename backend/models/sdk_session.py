from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import Index, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import text

from database.base import Base
from models.mixins import TimestampMixin


class SDKSession(Base, TimestampMixin):
    __tablename__ = "sdk_sessions"
    __table_args__ = (
        Index("ix_sdk_sessions_company_status", "company_id", "status"),
        Index("ix_sdk_sessions_updated_at", "updated_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    company_id: Mapped[str] = mapped_column(String(128), nullable=False)
    api_key_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    workflow_type: Mapped[str] = mapped_column(String(64), nullable=False, server_default="generic")
    current_page: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, server_default="active")
    friction_level: Mapped[str] = mapped_column(String(16), nullable=False, server_default="low")
    completion_percent: Mapped[int] = mapped_column(nullable=False, server_default="0")
    context: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, server_default=text("'{}'::jsonb"))

    events: Mapped[list["SDKEvent"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
    )
