"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-05-12

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "fuel_records",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("vehicle_id", sa.String(50), nullable=False),
        sa.Column("driver_name", sa.String(100), nullable=True),
        sa.Column("liters", sa.Float(), nullable=False),
        sa.Column("fuel_type", sa.String(30), nullable=True),
        sa.Column("station", sa.String(100), nullable=True),
        sa.Column("cost_per_liter", sa.Float(), nullable=True),
        sa.Column("total_cost", sa.Float(), nullable=True),
        sa.Column("load_datetime", sa.DateTime(timezone=True), nullable=False),
        sa.Column("odometer_km", sa.Float(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_valid", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("is_duplicate", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("is_out_of_hours", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("batch_id", sa.String(36), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_fuel_records_vehicle_id", "fuel_records", ["vehicle_id"])
    op.create_index("ix_fuel_records_load_datetime", "fuel_records", ["load_datetime"])
    op.create_index("ix_fuel_records_batch_id", "fuel_records", ["batch_id"])

    anomaly_type = sa.Enum(
        "invalid_liters", "duplicate", "out_of_hours",
        name="anomalytype",
    )
    anomaly_type.create(op.get_bind())

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("batch_id", sa.String(36), nullable=False),
        sa.Column("anomaly_type", sa.Enum("invalid_liters", "duplicate", "out_of_hours", name="anomalytype"), nullable=False),
        sa.Column("fuel_record_id", sa.BigInteger(), nullable=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_audit_logs_batch_id", "audit_logs", ["batch_id"])


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("fuel_records")
    sa.Enum(name="anomalytype").drop(op.get_bind())
