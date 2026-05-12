import io
import uuid
from datetime import datetime

import pandas as pd
from sqlalchemy import func, select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.fuel import AnomalyType, AuditLog, FuelRecord
from app.schemas.fuel import AuditSummary, DuplicateGroup, UploadResult, ValidationDetail
from app.utils.validators import (
    detect_duplicates,
    detect_out_of_hours,
    normalize_columns,
    validate_liters,
    REQUIRED_COLUMNS,
)


async def process_csv(file_bytes: bytes, filename: str, db: AsyncSession) -> UploadResult:
    batch_id = str(uuid.uuid4())

    try:
        df = pd.read_csv(io.BytesIO(file_bytes))
    except Exception as exc:
        raise ValueError(f"No se pudo leer el CSV: {exc}") from exc

    df = normalize_columns(df)

    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Columnas obligatorias faltantes: {missing}")

    df["load_datetime"] = pd.to_datetime(df["load_datetime"], errors="coerce")
    df = df.dropna(subset=["load_datetime"])

    valid_liters_mask, liter_issues = validate_liters(df)
    dup_mask, dup_issues = detect_duplicates(df)
    ooh_mask, ooh_issues = detect_out_of_hours(df)

    all_issues: list[ValidationDetail] = [
        ValidationDetail(**i) for i in liter_issues + dup_issues + ooh_issues
    ]

    records: list[FuelRecord] = []
    for idx, row in df.iterrows():
        record = FuelRecord(
            batch_id=batch_id,
            vehicle_id=str(row["vehicle_id"]).strip(),
            driver_name=_safe_str(row, "driver_name"),
            liters=float(row["liters"]) if pd.notna(row["liters"]) else 0.0,
            fuel_type=_safe_str(row, "fuel_type"),
            station=_safe_str(row, "station"),
            cost_per_liter=_safe_float(row, "cost_per_liter"),
            total_cost=_safe_float(row, "total_cost"),
            load_datetime=row["load_datetime"].to_pydatetime(),
            odometer_km=_safe_float(row, "odometer_km"),
            notes=_safe_str(row, "notes"),
            is_valid=bool(valid_liters_mask.iloc[idx] if hasattr(valid_liters_mask, 'iloc') else valid_liters_mask[idx]),
            is_duplicate=bool(dup_mask.iloc[idx] if hasattr(dup_mask, 'iloc') else dup_mask[idx]),
            is_out_of_hours=bool(ooh_mask.iloc[idx] if hasattr(ooh_mask, 'iloc') else ooh_mask[idx]),
        )
        records.append(record)

    db.add_all(records)
    await db.flush()

    audit_logs: list[AuditLog] = []
    for issue in liter_issues:
        audit_logs.append(AuditLog(
            batch_id=batch_id,
            anomaly_type=AnomalyType.INVALID_LITERS,
            description=issue["issue"],
        ))
    for issue in dup_issues:
        audit_logs.append(AuditLog(
            batch_id=batch_id,
            anomaly_type=AnomalyType.DUPLICATE,
            description=issue["issue"],
        ))
    for issue in ooh_issues:
        audit_logs.append(AuditLog(
            batch_id=batch_id,
            anomaly_type=AnomalyType.OUT_OF_HOURS,
            description=issue["issue"],
        ))

    if audit_logs:
        db.add_all(audit_logs)

    await db.commit()

    return UploadResult(
        batch_id=batch_id,
        total_rows=len(df),
        saved=len(records),
        invalid_liters=len(liter_issues),
        duplicates=len(dup_issues),
        out_of_hours=len(ooh_issues),
        anomalies=all_issues,
        message=f"CSV '{filename}' procesado exitosamente. {len(records)} registros guardados.",
    )


async def get_records(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 100,
    vehicle_id: str | None = None,
    batch_id: str | None = None,
    only_anomalies: bool = False,
) -> list[FuelRecord]:
    stmt = select(FuelRecord)
    filters = []
    if vehicle_id:
        filters.append(FuelRecord.vehicle_id == vehicle_id)
    if batch_id:
        filters.append(FuelRecord.batch_id == batch_id)
    if only_anomalies:
        filters.append(
            (FuelRecord.is_valid == False) |  # noqa: E712
            (FuelRecord.is_duplicate == True) |  # noqa: E712
            (FuelRecord.is_out_of_hours == True)  # noqa: E712
        )
    if filters:
        stmt = stmt.where(and_(*filters))
    stmt = stmt.offset(skip).limit(limit).order_by(FuelRecord.load_datetime.desc())
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_record_by_id(db: AsyncSession, record_id: int) -> FuelRecord | None:
    result = await db.execute(select(FuelRecord).where(FuelRecord.id == record_id))
    return result.scalar_one_or_none()


async def delete_record(db: AsyncSession, record_id: int) -> bool:
    record = await get_record_by_id(db, record_id)
    if not record:
        return False
    await db.delete(record)
    await db.commit()
    return True


async def get_invalid_liters(db: AsyncSession) -> list[FuelRecord]:
    result = await db.execute(
        select(FuelRecord)
        .where(FuelRecord.is_valid == False)  # noqa: E712
        .order_by(FuelRecord.load_datetime.desc())
    )
    return list(result.scalars().all())


async def get_duplicates(db: AsyncSession) -> list[DuplicateGroup]:
    result = await db.execute(
        select(FuelRecord).where(FuelRecord.is_duplicate == True).order_by(  # noqa: E712
            FuelRecord.vehicle_id, FuelRecord.load_datetime
        )
    )
    records = list(result.scalars().all())

    groups: dict[tuple, DuplicateGroup] = {}
    for r in records:
        key = (r.vehicle_id, str(r.load_datetime), r.liters)
        if key not in groups:
            groups[key] = DuplicateGroup(
                vehicle_id=r.vehicle_id,
                load_datetime=str(r.load_datetime),
                liters=r.liters,
                record_ids=[r.id],
                count=1,
            )
        else:
            groups[key].record_ids.append(r.id)
            groups[key].count += 1

    return list(groups.values())


async def get_out_of_hours(db: AsyncSession) -> list[FuelRecord]:
    result = await db.execute(
        select(FuelRecord)
        .where(FuelRecord.is_out_of_hours == True)  # noqa: E712
        .order_by(FuelRecord.load_datetime.desc())
    )
    return list(result.scalars().all())


async def get_audit_summary(db: AsyncSession) -> AuditSummary:
    total = (await db.execute(select(func.count()).select_from(FuelRecord))).scalar_one()
    valid = (await db.execute(
        select(func.count()).select_from(FuelRecord).where(
            FuelRecord.is_valid == True,  # noqa: E712
            FuelRecord.is_duplicate == False,  # noqa: E712
            FuelRecord.is_out_of_hours == False,  # noqa: E712
        )
    )).scalar_one()
    invalid_lit = (await db.execute(
        select(func.count()).select_from(FuelRecord).where(FuelRecord.is_valid == False)  # noqa: E712
    )).scalar_one()
    dups = (await db.execute(
        select(func.count()).select_from(FuelRecord).where(FuelRecord.is_duplicate == True)  # noqa: E712
    )).scalar_one()
    ooh = (await db.execute(
        select(func.count()).select_from(FuelRecord).where(FuelRecord.is_out_of_hours == True)  # noqa: E712
    )).scalar_one()

    total_liters = (await db.execute(select(func.sum(FuelRecord.liters)))).scalar_one() or 0.0
    total_cost = (await db.execute(select(func.sum(FuelRecord.total_cost)))).scalar_one()

    by_vehicle_rows = await db.execute(
        select(FuelRecord.vehicle_id, func.count().label("count"), func.sum(FuelRecord.liters).label("liters"))
        .group_by(FuelRecord.vehicle_id)
    )
    by_vehicle = {
        row.vehicle_id: {"count": row.count, "total_liters": float(row.liters or 0)}
        for row in by_vehicle_rows
    }

    batch_rows = await db.execute(
        select(FuelRecord.batch_id).distinct().order_by(FuelRecord.created_at.desc()).limit(10)
    )
    batches = [r.batch_id for r in batch_rows if r.batch_id]

    return AuditSummary(
        total_records=total,
        valid_records=valid,
        invalid_liters_count=invalid_lit,
        duplicates_count=dups,
        out_of_hours_count=ooh,
        total_liters=float(total_liters),
        total_cost=float(total_cost) if total_cost else None,
        records_by_vehicle=by_vehicle,
        recent_batches=batches,
    )


def _safe_str(row: pd.Series, col: str) -> str | None:
    val = row.get(col)
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    return str(val).strip() or None


def _safe_float(row: pd.Series, col: str) -> float | None:
    val = row.get(col)
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    try:
        return float(val)
    except (ValueError, TypeError):
        return None
