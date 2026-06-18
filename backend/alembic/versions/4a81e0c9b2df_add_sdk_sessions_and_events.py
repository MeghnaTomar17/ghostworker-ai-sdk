"""add sdk sessions and events

Revision ID: 4a81e0c9b2df
Revises: 9b2d4c8f1a6e
Create Date: 2026-06-12 21:18:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "4a81e0c9b2df"
down_revision: Union[str, Sequence[str], None] = "9b2d4c8f1a6e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "sdk_sessions",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("company_id", sa.String(length=128), nullable=False),
        sa.Column("api_key_hash", sa.String(length=128), nullable=True),
        sa.Column("workflow_type", sa.String(length=64), server_default="generic", nullable=False),
        sa.Column("current_page", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=32), server_default="active", nullable=False),
        sa.Column("friction_level", sa.String(length=16), server_default="low", nullable=False),
        sa.Column("completion_percent", sa.Integer(), server_default="0", nullable=False),
        sa.Column("context", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_sdk_sessions_company_status", "sdk_sessions", ["company_id", "status"], unique=False)
    op.create_index("ix_sdk_sessions_updated_at", "sdk_sessions", ["updated_at"], unique=False)
    op.create_table(
        "sdk_events",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("session_id", sa.UUID(), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["sdk_sessions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_sdk_events_event_type", "sdk_events", ["event_type"], unique=False)
    op.create_index("ix_sdk_events_session_created_at", "sdk_events", ["session_id", "created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_sdk_events_session_created_at", table_name="sdk_events")
    op.drop_index("ix_sdk_events_event_type", table_name="sdk_events")
    op.drop_table("sdk_events")
    op.drop_index("ix_sdk_sessions_updated_at", table_name="sdk_sessions")
    op.drop_index("ix_sdk_sessions_company_status", table_name="sdk_sessions")
    op.drop_table("sdk_sessions")
