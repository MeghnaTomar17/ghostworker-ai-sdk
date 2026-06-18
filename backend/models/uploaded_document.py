import uuid

from sqlalchemy import ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import text

from database.base import Base
from models.mixins import TimestampMixin


class UploadedDocument(Base, TimestampMixin):
    __tablename__ = "uploaded_documents"
    __table_args__ = (
        UniqueConstraint("workflow_id", "doc_type", name="uq_uploaded_documents_workflow_doc_type"),
        Index("ix_uploaded_documents_workflow_id", "workflow_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    workflow_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("workflows.id", ondelete="CASCADE"),
        nullable=False,
    )
    doc_type: Mapped[str] = mapped_column(String(64), nullable=False)
    file_path: Mapped[str] = mapped_column(Text, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(128), nullable=False)
    extraction_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        server_default="pending",
    )

    workflow: Mapped["Workflow"] = relationship(back_populates="uploaded_documents")
    extracted_fields: Mapped[list["ExtractedField"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
    )
