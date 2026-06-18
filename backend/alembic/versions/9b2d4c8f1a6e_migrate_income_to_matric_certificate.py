"""migrate income certificate to matric certificate

Revision ID: 9b2d4c8f1a6e
Revises: 7fc2436aced5
Create Date: 2026-06-11 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "9b2d4c8f1a6e"
down_revision: Union[str, Sequence[str], None] = "7fc2436aced5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        UPDATE uploaded_documents
        SET doc_type = 'matric_certificate'
        WHERE doc_type = 'income_certificate'
        """
    )
    op.execute(
        """
        UPDATE extracted_fields
        SET fields = jsonb_set(fields, '{document_type}', '"matric_certificate"', true)
        WHERE fields ->> 'document_type' = 'income_certificate'
        """
    )
    op.execute(
        """
        UPDATE extracted_fields
        SET fields = jsonb_set(fields, '{document_title}', '"10th Matric Certificate"', true)
        WHERE fields ->> 'document_title' = 'Income Certificate'
        """
    )


def downgrade() -> None:
    op.execute(
        """
        UPDATE uploaded_documents
        SET doc_type = 'income_certificate'
        WHERE doc_type = 'matric_certificate'
        """
    )
    op.execute(
        """
        UPDATE extracted_fields
        SET fields = jsonb_set(fields, '{document_type}', '"income_certificate"', true)
        WHERE fields ->> 'document_type' = 'matric_certificate'
        """
    )
    op.execute(
        """
        UPDATE extracted_fields
        SET fields = jsonb_set(fields, '{document_title}', '"Income Certificate"', true)
        WHERE fields ->> 'document_title' = '10th Matric Certificate'
        """
    )
