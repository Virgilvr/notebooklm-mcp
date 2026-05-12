"""add FK audit_logs.fuel_record_id → fuel_records.id

Revision ID: 0002
Revises: 0001
Create Date: 2026-05-12

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index("ix_audit_logs_fuel_record_id", "audit_logs", ["fuel_record_id"])
    op.create_foreign_key(
        "fk_audit_logs_fuel_record_id",
        "audit_logs",
        "fuel_records",
        ["fuel_record_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint("fk_audit_logs_fuel_record_id", "audit_logs", type_="foreignkey")
    op.drop_index("ix_audit_logs_fuel_record_id", "audit_logs")
