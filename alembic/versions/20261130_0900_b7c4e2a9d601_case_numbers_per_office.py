"""Make case numbers unique within each office.

Revision ID: b7c4e2a9d601
Revises: a1b2c3d4e501
Create Date: 2026-11-30 09:00:00
"""
from typing import Sequence, Union

from alembic import op


revision: str = "b7c4e2a9d601"
down_revision: Union[str, None] = "a1b2c3d4e501"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # The old global unique index conflicts with the per-office number allocator.
    op.drop_index("ix_law_cases_case_number", table_name="law_cases")
    op.create_index("ix_law_cases_case_number", "law_cases", ["case_number"], unique=False)
    op.create_index(
        "uq_law_cases_office_case_number",
        "law_cases",
        ["office_id", "case_number"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("uq_law_cases_office_case_number", table_name="law_cases")
    op.drop_index("ix_law_cases_case_number", table_name="law_cases")
    op.create_index("ix_law_cases_case_number", "law_cases", ["case_number"], unique=True)
