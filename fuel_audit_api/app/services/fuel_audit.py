import io
import os
import uuid
from typing import Any

import pandas as pd
from sqlalchemy import case, func, select, and_, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.fuel import AnomalyType, AuditLog, FuelRecord
from app.schemas.fuel import AuditSummary, DuplicateGroup, UploadResult, ValidationDetail
from app.utils.validators import (
    detect_duplicates,
    detect_out_of_hours,
    normalize_columns,
    sanitize_string_columns,
    validate_liters,
    REQUIRED_COLUMNS,
)


async def process_csv(file_bytes: bytes, filename: str, db: AsyncSession) -> UploadResult:
    batch_id = str(uuid.uuid4())
    # Sanitizar filename antes de usarlo en mensajes (evita log injection)
    safe_filename = os.path.basename(filename).replace("\n", "").replace("\r", "")[:200]

    try:
        df = pd.read_csv(io.BytesIO(file_bytes))
    except pd.errors.ParserError as exc:
        raise ValueError(f"CSV malformado: {exc}") from exc
    except pd.errors.EmptyDataError as exc:
        raise ValueError("El archivo CSV está vacío") from exc

    original_row_count = len(df)
    df = normalize_columns(df)

    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Columnas obligatorias faltantes: {sorted(missing)}")

    # Sanitizar columnas de texto contra CSV injection
    df = sanitize_string_columns(df)

    df["load_datetime"] = pd.to_datetime(df["load_datetime"], errors="coerce")
    dropped_datetime = int(df["load_datetime"].isna().sum())
    df = df.dropna(subset=["load_datetime"]).reset_index(drop=True)

    # Convertir litros a numérico en copia — no muta el df original para los validators
    liters_numeric = pd.to_numeric(df["liters"], errors="coerce")
    df = df.assign(liters=liters_numeric)

    valid_liters_mask, liter_issues = validate_liters(df)
    dup_mask, dup_issues = detect_duplicates(df)
    ooh_mask, ooh_issues = detect_out_of_hours(df)

    all_issues: list[ValidationDetail] = [
        ValidationDetail(**i) for i in liter_issues + dup_issues + ooh_issues
    ]

    # Construcción vectorizada de flags — reemplaza el lento df.iterrows()
    records: list[FuelRecord] = []
    for pos in range(len(df)):
        row = df.iloc[pos]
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
            # Usamos .iloc[pos] ya que el índice fue reseteado con reset_index(drop=True)
            is_valid=bool(valid_liters_mask.iloc[pos]),
            is_duplicate=bool(dup_mask.iloc[pos]),
            is_out_of_hours=bool(ooh_mask.iloc[pos]),
        )
        records.append(record)

    try:
        db.add_all(records)
        await db.flush()  # Obtiene los IDs antes de crear los AuditLog

        audit_logs: list[AuditLog] = []
        # Mapear row index → record para asignar fuel_record_id en los AuditLog
        for issue in liter_issues:
            row_pos = issue["row"] - 2  # invertir el +2 aplicado en _issue()
            rec_id = records[row_pos].id if 0 <= row_pos < len(records) else None
            audit_logs.append(AuditLog(
                batch_id=batch_id,
                anomaly_type=AnomalyType.INVALID_LITERS,
                fuel_record_id=rec_id,
                description=issue["issue"],
            ))
        for issue in dup_issues:
            row_pos = issue["row"] - 2
            rec_id = records[row_pos].id if 0 <= row_pos < len(records) else None
            audit_logs.append(AuditLog(
                batch_id=batch_id,
                anomaly_type=AnomalyType.DUPLICATE,
                fuel_record_id=rec_id,
                description=issue["issue"],
            ))
        for issue in ooh_issues:
            row_pos = issue["row"] - 2
            rec_id = records[row_pos].id if 0 <= row_pos < len(records) else None
            audit_logs.append(AuditLog(
                batch_id=batch_id,
                anomaly_type=AnomalyType.OUT_OF_HOURS,
                fuel_record_id=rec_id,
                description=issue["issue"],
            ))

        if audit_logs:
            db.add_all(audit_logs)

        await db.commit()
    except Exception:
        await db.rollback()
        raise

    dropped_note = f" ({dropped_datetime} filas descartadas por fecha inválida)" if dropped_datetime else ""
    return UploadResult(
        batch_id=batch_id,
        total_rows=original_row_count,
        saved=len(records),
        dropped_datetime=dropped_datetime,
        invalid_liters=len(liter_issues),
        duplicates=len(dup_issues),
        out_of_hours=len(ooh_issues),
        anomalies=all_issues,
        message=f"CSV '{safe_filename}' procesado. {len(records)} registros guardados{dropped_note}.",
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


async def get_invalid_liters(
    db: AsyncSession, skip: int = 0, limit: int = 100
) -> list[FuelRecord]:
    result = await db.execute(
        select(FuelRecord)
        .where(FuelRecord.is_valid == False)  # noqa: E712
        .order_by(FuelRecord.load_datetime.desc())
        .offset(skip)
        .limit(limit)
    )
    return list(result.scalars().all())


async def get_duplicates(
    db: AsyncSession, skip: int = 0, limit: int = 100
) -> list[DuplicateGroup]:
    """Agrupa duplicados en SQL con GROUP BY — evita cargar toda la tabla en Python."""
    stmt = text("""
        SELECT
            vehicle_id,
            load_datetime::text AS load_datetime,
            liters,
            array_agg(id ORDER BY id) AS record_ids,
            count(*) AS cnt
        FROM fuel_records
        WHERE is_duplicate = TRUE
        GROUP BY vehicle_id, load_datetime, liters
        ORDER BY vehicle_id, load_datetime
        LIMIT :limit OFFSET :skip
    """)
    result = await db.execute(stmt, {"limit": limit, "skip": skip})
    return [
        DuplicateGroup(
            vehicle_id=row.vehicle_id,
            load_datetime=row.load_datetime,
            liters=row.liters,
            record_ids=list(row.record_ids),
            count=row.cnt,
        )
        for row in result
    ]


async def get_out_of_hours(
    db: AsyncSession, skip: int = 0, limit: int = 100
) -> list[FuelRecord]:
    result = await db.execute(
        select(FuelRecord)
        .where(FuelRecord.is_out_of_hours == True)  # noqa: E712
        .order_by(FuelRecord.load_datetime.desc())
        .offset(skip)
        .limit(limit)
    )
    return list(result.scalars().all())


async def get_audit_summary(db: AsyncSession) -> AuditSummary:
    """
    Una sola query con CASE WHEN reemplaza las 7 consultas seriales originales.
    """
    agg = await db.execute(
        select(
            func.count().label("total"),
            func.sum(
                case((
                    (FuelRecord.is_valid == True) &  # noqa: E712
                    (FuelRecord.is_duplicate == False) &  # noqa: E712
                    (FuelRecord.is_out_of_hours == False),  # noqa: E712
                    1,
                ), else_=0)
            ).label("valid"),
            func.sum(
                case(((FuelRecord.is_valid == False), 1), else_=0)  # noqa: E712
            ).label("invalid_lit"),
            func.sum(
                case(((FuelRecord.is_duplicate == True), 1), else_=0)  # noqa: E712
            ).label("dups"),
            func.sum(
                case(((FuelRecord.is_out_of_hours == True), 1), else_=0)  # noqa: E712
            ).label("ooh"),
            func.coalesce(func.sum(FuelRecord.liters), 0.0).label("total_liters"),
            func.sum(FuelRecord.total_cost).label("total_cost"),
        )
    )
    row = agg.one()

    by_vehicle_rows = await db.execute(
        select(
            FuelRecord.vehicle_id,
            func.count().label("count"),
            func.sum(FuelRecord.liters).label("liters"),
        ).group_by(FuelRecord.vehicle_id)
    )
    by_vehicle: dict[str, Any] = {
        r.vehicle_id: {"count": r.count, "total_liters": float(r.liters or 0)}
        for r in by_vehicle_rows
    }

    batch_rows = await db.execute(
        select(FuelRecord.batch_id)
        .distinct()
        .order_by(FuelRecord.created_at.desc())
        .limit(10)
    )
    batches = [r.batch_id for r in batch_rows if r.batch_id]

    return AuditSummary(
        total_records=row.total,
        valid_records=row.valid or 0,
        invalid_liters_count=row.invalid_lit or 0,
        duplicates_count=row.dups or 0,
        out_of_hours_count=row.ooh or 0,
        total_liters=float(row.total_liters),
        total_cost=float(row.total_cost) if row.total_cost else None,
        records_by_vehicle=by_vehicle,
        recent_batches=batches,
    )


def _safe_str(row: pd.Series, col: str) -> str | None:
    val = row.get(col)
    if val is None or pd.isna(val):  # pd.isna cubre float, numpy.float64, None, pd.NA
        return None
    return str(val).strip() or None


def _safe_float(row: pd.Series, col: str) -> float | None:
    val = row.get(col)
    if val is None or pd.isna(val):
        return None
    try:
        return float(val)
    except (ValueError, TypeError):
        return None
