from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class FuelRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vehicle_id: str
    driver_name: str | None
    liters: float
    fuel_type: str | None
    station: str | None
    cost_per_liter: float | None
    total_cost: float | None
    load_datetime: datetime
    odometer_km: float | None
    notes: str | None
    is_valid: bool
    is_duplicate: bool
    is_out_of_hours: bool
    created_at: datetime
    batch_id: str | None


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    batch_id: str
    anomaly_type: str
    fuel_record_id: int | None
    description: str
    created_at: datetime


class ValidationDetail(BaseModel):
    row: int
    vehicle_id: str
    load_datetime: str
    liters: float
    issue: str


class DuplicateGroup(BaseModel):
    vehicle_id: str
    load_datetime: str
    liters: float
    record_ids: list[int]
    count: int


class UploadResult(BaseModel):
    batch_id: str
    total_rows: int
    saved: int
    dropped_datetime: int = Field(
        default=0,
        description="Filas descartadas por fecha/hora inválida o no parseable",
    )
    invalid_liters: int
    duplicates: int
    out_of_hours: int
    anomalies: list[ValidationDetail] = Field(default_factory=list)
    message: str


class AuditSummary(BaseModel):
    total_records: int
    valid_records: int
    invalid_liters_count: int
    duplicates_count: int
    out_of_hours_count: int
    total_liters: float
    total_cost: float | None
    records_by_vehicle: dict[str, Any]
    recent_batches: list[str]


class PaginatedFuelRecords(BaseModel):
    total: int
    skip: int
    limit: int
    items: list[FuelRecordOut]
