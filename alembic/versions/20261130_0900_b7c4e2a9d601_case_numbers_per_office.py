"""Make case numbers unique within each office.

Revision ID: b7c4e2a9d601
Revises: a1b2c3d4e501
Create Date: 2026-11-30 09:00:00
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b7c4e2a9d601"
down_revision: Union[str, None] = "a1b2c3d4e501"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # The old global unique index conflicts with the per-office number allocator.
    bind = op.get_bind()
    indexes = {index["name"]: index for index in sa.inspect(bind).get_indexes("law_cases")}

    case_number_index = indexes.get("ix_law_cases_case_number")
    if case_number_index and (
        case_number_index["unique"]
        or case_number_index["column_names"] != ["case_number"]
    ):
        op.drop_index("ix_law_cases_case_number", table_name="law_cases")
        indexes.pop("ix_law_cases_case_number")
    if "ix_law_cases_case_number" not in indexes:
        op.create_index("ix_law_cases_case_number", "law_cases", ["case_number"], unique=False)

    office_case_index = indexes.get("uq_law_cases_office_case_number")
    if office_case_index and (
        not office_case_index["unique"]
        or office_case_index["column_names"] != ["office_id", "case_number"]
    ):
        op.drop_index("uq_law_cases_office_case_number", table_name="law_cases")
        office_case_index = None
    if office_case_index is None:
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
