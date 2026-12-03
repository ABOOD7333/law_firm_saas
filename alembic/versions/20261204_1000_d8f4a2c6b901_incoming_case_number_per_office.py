"""Add per-office incoming case numbering.

Revision ID: d8f4a2c6b901
Revises: b7c4e2a9d601
Create Date: 2026-12-04 10:00:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d8f4a2c6b901"
down_revision: Union[str, None] = "b7c4e2a9d601"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "law_incoming_cases" not in tables:
        return

    columns = {column["name"]: column for column in inspector.get_columns("law_incoming_cases")}
    internal_number_was_missing = "internal_number" not in columns
    if internal_number_was_missing:
        op.add_column(
            "law_incoming_cases",
            sa.Column("internal_number", sa.Text(), nullable=True),
        )

    rows = bind.execute(
        sa.text(
            "SELECT id, office_id, internal_number FROM law_incoming_cases "
            "ORDER BY office_id, id"
        )
    ).mappings().all()

    max_number_by_office = {}
    occupied_by_office = {}
    record_count_by_office = {}
    for row in rows:
        office_id = row["office_id"]
        record_count_by_office[office_id] = record_count_by_office.get(office_id, 0) + 1
        occupied = occupied_by_office.setdefault(office_id, set())
        value = (row["internal_number"] or "").strip()
        if value:
            occupied.add(value)
            if value.isdigit():
                max_number_by_office[office_id] = max(
                    max_number_by_office.get(office_id, 0), int(value)
                )

    for row in rows:
        if (row["internal_number"] or "").strip():
            continue
        office_id = row["office_id"]
        next_number = max_number_by_office.get(office_id, 0) + 1
        if not internal_number_was_missing:
            next_number = max(next_number, record_count_by_office.get(office_id, 0) + 1)
        occupied = occupied_by_office.setdefault(office_id, set())
        while str(next_number) in occupied:
            next_number += 1
        value = str(next_number)
        bind.execute(
            sa.text(
                "UPDATE law_incoming_cases SET internal_number = :number WHERE id = :id"
            ),
            {"number": value, "id": row["id"]},
        )
        occupied.add(value)
        max_number_by_office[office_id] = next_number

    if columns.get("internal_number", {}).get("nullable", True):
        with op.batch_alter_table("law_incoming_cases") as batch_op:
            batch_op.alter_column(
                "internal_number",
                existing_type=sa.Text(),
                nullable=False,
            )

    indexes = {index["name"]: index for index in sa.inspect(bind).get_indexes("law_incoming_cases")}
    if "ix_law_incoming_cases_internal_number" not in indexes:
        op.create_index(
            "ix_law_incoming_cases_internal_number",
            "law_incoming_cases",
            ["internal_number"],
            unique=False,
        )
        indexes["ix_law_incoming_cases_internal_number"] = {}
    if "ix_law_incoming_cases_office_internal_number" not in indexes:
        op.create_index(
            "ix_law_incoming_cases_office_internal_number",
            "law_incoming_cases",
            ["office_id", "internal_number"],
            unique=False,
        )

    if "law_incoming_case_sequences" not in tables:
        op.create_table(
            "law_incoming_case_sequences",
            sa.Column(
                "office_id",
                sa.Integer(),
                sa.ForeignKey("law_offices.id", ondelete="CASCADE"),
                primary_key=True,
            ),
            sa.Column("last_number", sa.Integer(), nullable=False),
        )

    for office_id, last_number in max_number_by_office.items():
        bind.execute(
            sa.text(
                "INSERT INTO law_incoming_case_sequences (office_id, last_number) "
                "VALUES (:office_id, :last_number) "
                "ON CONFLICT (office_id) DO UPDATE "
                "SET last_number = CASE "
                "WHEN law_incoming_case_sequences.last_number < excluded.last_number "
                "THEN excluded.last_number ELSE law_incoming_case_sequences.last_number END"
            ),
            {"office_id": office_id, "last_number": last_number},
        )

    # Keep the next new number above the office's existing record count, even
    # when legacy values used a non-numeric format.
    for office_id, record_count in record_count_by_office.items():
        bind.execute(
            sa.text(
                "INSERT INTO law_incoming_case_sequences (office_id, last_number) "
                "VALUES (:office_id, :last_number) "
                "ON CONFLICT (office_id) DO UPDATE "
                "SET last_number = CASE "
                "WHEN law_incoming_case_sequences.last_number < excluded.last_number "
                "THEN excluded.last_number ELSE law_incoming_case_sequences.last_number END"
            ),
            {"office_id": office_id, "last_number": record_count},
        )


def downgrade() -> None:
    bind = op.get_bind()
    tables = set(sa.inspect(bind).get_table_names())
    if "law_incoming_case_sequences" in tables:
        op.drop_table("law_incoming_case_sequences")
    if "law_incoming_cases" in tables:
        indexes = {
            index["name"] for index in sa.inspect(bind).get_indexes("law_incoming_cases")
        }
        if "ix_law_incoming_cases_office_internal_number" in indexes:
            op.drop_index(
                "ix_law_incoming_cases_office_internal_number",
                table_name="law_incoming_cases",
            )
