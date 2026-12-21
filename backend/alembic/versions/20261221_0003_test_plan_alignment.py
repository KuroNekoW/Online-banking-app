"""Add fields and constraints required by test plan workflows.

Revision ID: 20261221_0003
Revises: 20261107_0002
Create Date: 2026-12-21
"""

from alembic import op
import sqlalchemy as sa

revision = "20261221_0003"
down_revision = "20261107_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "transfers", sa.Column("destination_account_number", sa.String(34)), schema="banking"
    )
    op.add_column(
        "transfers", sa.Column("destination_bank_code", sa.String(32)), schema="banking"
    )
    op.execute(
        "UPDATE banking.transfers AS t "
        "SET destination_account_number = a.account_number "
        "FROM banking.accounts AS a "
        "WHERE t.destination_account_id = a.id"
    )
    op.add_column(
        "otp_challenges", sa.Column("pending_email", sa.String(320)), schema="banking"
    )

def downgrade() -> None:
    op.drop_column("otp_challenges", "pending_email", schema="banking")
    op.drop_column("transfers", "destination_bank_code", schema="banking")
    op.drop_column("transfers", "destination_account_number", schema="banking")
