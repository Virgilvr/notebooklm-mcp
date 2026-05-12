from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import (
    BigInteger, Boolean, DateTime, Enum, Float, ForeignKey,
    Integer, String, Text, func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class AnomalyType(str, PyEnum):
    INVALID_LITERS = "invalid_liters"
    DUPLICATE = "duplicate"
    OUT_OF_HOURS = "out_of_hours"


class FuelRecord(Base):
    __tablename__ = "fuel_records"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    vehicle_id: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    driver_name: Mapped[str | None] = mapped_column(String(100))
    liters: Mapped[float] = mapped_column(Float, nullable=False)
    fuel_type: Mapped[str | None] = mapped_column(String(30))
    station: Mapped[str | None] = mapped_column(String(100))
    cost_per_liter: Mapped[float | None] = mapped_column(Float)
    total_cost: Mapped[float | None] = mapped_column(Float)
    load_datetime: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    odometer_km: Mapped[float | None] = mapped_column(Float)
    notes: Mapped[str | None] = mapped_column(Text)

    # Flags de auditoría:
    # is_valid=False → litros fuera de rango
    # is_duplicate=True → mismo vehículo+datetime+litros ya existe en el batch
    # is_out_of_hours=True → carga fuera del horario permitido
    # Un registro puede tener múltiples flags simultáneamente.
    is_valid: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_out_of_hours: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    batch_id: Mapped[str | None] = mapped_column(String(36), index=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    anomaly_type: Mapped[str] = mapped_column(Enum(AnomalyType), nullable=False)
    # FK explícita — antes era un BigInteger sin constraint, audit_log huérfano era posible
    fuel_record_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("fuel_records.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
