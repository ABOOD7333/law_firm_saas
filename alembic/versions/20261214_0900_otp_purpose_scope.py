"""Persist OTP purpose and indexes for shared OTP storage.

Revision ID: 20261214_otp_purpose
Revises: 7c91e2a4b6d8
Create Date: 2026-12-14 09:00:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261214_otp_purpose"
down_revision: Union[str, None] = "7c91e2a4b6d8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "auth_otp_tokens" not in inspector.get_table_names():
        return

    columns = {column["name"] for column in inspector.get_columns("auth_otp_tokens")}
    if "purpose" not in columns:
        op.add_column(
            "auth_otp_tokens",
            sa.Column("purpose", sa.Text(), nullable=False, server_default=sa.text("'legacy'")),
        )

    # Preserve only the newest unused row before enforcing the one-live-code rule.
    op.execute(sa.text("""
        UPDATE auth_otp_tokens
        SET consumed_at = CAST(CURRENT_TIMESTAMP AS TEXT)
        WHERE consumed_at IS NULL
          AND id NOT IN (
              SELECT MAX(id) FROM auth_otp_tokens
              WHERE consumed_at IS NULL
              GROUP BY identifier, purpose
          )
    """))

    indexes = {index["name"] for index in sa.inspect(op.get_bind()).get_indexes("auth_otp_tokens")}
    if "ix_auth_otp_tokens_purpose" not in indexes:
        op.create_index("ix_auth_otp_tokens_purpose", "auth_otp_tokens", ["purpose"])
    if "ix_auth_otp_identifier_purpose_state" not in indexes:
        op.create_index(
            "ix_auth_otp_identifier_purpose_state",
            "auth_otp_tokens",
            ["identifier", "purpose", "consumed_at", "expires_at"],
        )
    if "uq_auth_otp_active_identifier_purpose" not in indexes:
        op.create_index(
            "uq_auth_otp_active_identifier_purpose",
            "auth_otp_tokens",
            ["identifier", "purpose"],
            unique=True,
            sqlite_where=sa.text("consumed_at IS NULL"),
            postgresql_where=sa.text("consumed_at IS NULL"),
        )


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "auth_otp_tokens" not in inspector.get_table_names():
        return
    indexes = {index["name"] for index in inspector.get_indexes("auth_otp_tokens")}
    if "uq_auth_otp_active_identifier_purpose" in indexes:
        op.drop_index("uq_auth_otp_active_identifier_purpose", table_name="auth_otp_tokens")
    if "ix_auth_otp_identifier_purpose_state" in indexes:
        op.drop_index("ix_auth_otp_identifier_purpose_state", table_name="auth_otp_tokens")
    if "ix_auth_otp_tokens_purpose" in indexes:
        op.drop_index("ix_auth_otp_tokens_purpose", table_name="auth_otp_tokens")
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("auth_otp_tokens")}
    if "purpose" in columns:
        op.drop_column("auth_otp_tokens", "purpose")
