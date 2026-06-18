import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy import ForeignKey, Index, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import text

from database.base import Base
from models.mixins import TimestampMixin


class Workflow(Base, TimestampMixin):
    __tablename__ = "workflows"
    __table_args__ = (Index("ix_workflows_user_id_status", "user_id", "status"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default="pending",
    )
    confidence_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    automation_result_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)

    user: Mapped["User | None"] = relationship(back_populates="workflows")
    uploaded_documents: Mapped[list["UploadedDocument"]] = relationship(
        back_populates="workflow",
        cascade="all, delete-orphan",
    )
    extracted_fields: Mapped[list["ExtractedField"]] = relationship(
        back_populates="workflow",
        cascade="all, delete-orphan",
    )
    validation_results: Mapped[list["ValidationResult"]] = relationship(
        back_populates="workflow",
        cascade="all, delete-orphan",
    )
    workflow_logs: Mapped[list["WorkflowLog"]] = relationship(
        back_populates="workflow",
        cascade="all, delete-orphan",
    )
    agent_activities: Mapped[list["AgentActivity"]] = relationship(
        back_populates="workflow",
        cascade="all, delete-orphan",
    )
