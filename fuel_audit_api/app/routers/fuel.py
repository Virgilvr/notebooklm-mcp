from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.schemas.fuel import AuditSummary, DuplicateGroup, FuelRecordOut, UploadResult
from app.services import fuel_audit

router = APIRouter(prefix="/fuel", tags=["Combustible"])

_ALLOWED_CONTENT_TYPES = {"text/csv", "application/csv", "application/octet-stream", "text/plain"}


@router.post(
    "/upload",
    response_model=UploadResult,
    status_code=status.HTTP_201_CREATED,
    summary="Cargar CSV de combustible",
    description=(
        "Sube un archivo CSV con registros de carga de combustible. "
        "Valida litros, detecta duplicados y cargas fuera de horario, "
        "y persiste todos los registros en PostgreSQL."
    ),
)
async def upload_csv(
    request: Request,
    file: UploadFile = File(..., description="Archivo CSV con registros de combustible"),
    db: AsyncSession = Depends(get_db),
) -> UploadResult:
    # Verificar extensión
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Solo se aceptan archivos .csv",
        )

    # Verificar Content-Type (defensa en profundidad; la extensión puede ser falsificada)
    content_type = (file.content_type or "").split(";")[0].strip().lower()
    if content_type and content_type not in _ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Content-Type '{content_type}' no permitido para CSV",
        )

    # Verificar tamaño leyendo con límite — evita cargar archivos gigantes en RAM
    content = await file.read(settings.max_upload_bytes + 1)
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"El archivo supera el límite de {settings.max_upload_bytes // (1024*1024)} MB",
        )
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="El archivo está vacío")

    try:
        result = await fuel_audit.process_csv(content, file.filename, db)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    return result


@router.get(
    "/records",
    response_model=list[FuelRecordOut],
    summary="Listar registros de combustible",
)
async def list_records(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    vehicle_id: str | None = Query(None, description="Filtrar por ID de vehículo"),
    batch_id: str | None = Query(None, description="Filtrar por ID de lote (batch)"),
    only_anomalies: bool = Query(False, description="Solo registros con anomalías"),
    db: AsyncSession = Depends(get_db),
) -> list[FuelRecordOut]:
    return await fuel_audit.get_records(db, skip, limit, vehicle_id, batch_id, only_anomalies)


@router.get(
    "/records/{record_id}",
    response_model=FuelRecordOut,
    summary="Obtener registro por ID",
)
async def get_record(record_id: int, db: AsyncSession = Depends(get_db)) -> FuelRecordOut:
    record = await fuel_audit.get_record_by_id(db, record_id)
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Registro no encontrado")
    return record


@router.delete(
    "/records/{record_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar registro",
)
async def delete_record(record_id: int, db: AsyncSession = Depends(get_db)) -> None:
    deleted = await fuel_audit.delete_record(db, record_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Registro no encontrado")


@router.get(
    "/audit/invalid-liters",
    response_model=list[FuelRecordOut],
    summary="Registros con litros inválidos",
    description="Devuelve registros cuya cantidad de litros está fuera del rango configurado.",
)
async def invalid_liters(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
) -> list[FuelRecordOut]:
    return await fuel_audit.get_invalid_liters(db, skip, limit)


@router.get(
    "/audit/duplicates",
    response_model=list[DuplicateGroup],
    summary="Grupos de registros duplicados",
    description="Detecta registros con igual vehículo, fecha/hora y litros.",
)
async def duplicates(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
) -> list[DuplicateGroup]:
    return await fuel_audit.get_duplicates(db, skip, limit)


@router.get(
    "/audit/out-of-hours",
    response_model=list[FuelRecordOut],
    summary="Cargas fuera de horario",
    description="Devuelve registros realizados fuera del horario permitido.",
)
async def out_of_hours(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
) -> list[FuelRecordOut]:
    return await fuel_audit.get_out_of_hours(db, skip, limit)


@router.get(
    "/audit/summary",
    response_model=AuditSummary,
    summary="Resumen de auditoría",
    description="Estadísticas globales: totales, anomalías y agrupación por vehículo.",
)
async def audit_summary(db: AsyncSession = Depends(get_db)) -> AuditSummary:
    return await fuel_audit.get_audit_summary(db)
