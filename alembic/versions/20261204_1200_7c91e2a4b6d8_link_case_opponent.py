"""Link each case to its opposing party.

Revision ID: 7c91e2a4b6d8
Revises: d8f4a2c6b901
Create Date: 2026-12-04 12:00:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "7c91e2a4b6d8"
down_revision: Union[str, None] = "d8f4a2c6b901"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("law_cases")}
    if "opponent_party_id" in columns:
        return
    with op.batch_alter_table("law_cases") as batch_op:
        batch_op.add_column(sa.Column("opponent_party_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_law_cases_opponent_party_id_law_parties",
            "law_parties",
            ["opponent_party_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_index("ix_law_cases_opponent_party_id", ["opponent_party_id"], unique=False)


def downgrade() -> None:
    indexes = {index["name"] for index in sa.inspect(op.get_bind()).get_indexes("law_cases")}
    foreign_keys = {key["name"] for key in sa.inspect(op.get_bind()).get_foreign_keys("law_cases")}
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("law_cases")}
    if "opponent_party_id" not in columns:
        return
    with op.batch_alter_table("law_cases") as batch_op:
        if "ix_law_cases_opponent_party_id" in indexes:
            batch_op.drop_index("ix_law_cases_opponent_party_id")
        if "fk_law_cases_opponent_party_id_law_parties" in foreign_keys:
            batch_op.drop_constraint("fk_law_cases_opponent_party_id_law_parties", type_="foreignkey")
        batch_op.drop_column("opponent_party_id")
