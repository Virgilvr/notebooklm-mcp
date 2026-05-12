import pandas as pd

from app.config import settings


REQUIRED_COLUMNS = {"vehicle_id", "liters", "load_datetime"}

COLUMN_ALIASES = {
    "vehiculo": "vehicle_id",
    "vehicle": "vehicle_id",
    "patente": "vehicle_id",
    "litros": "liters",
    "lts": "liters",
    "fecha": "load_datetime",
    "fecha_carga": "load_datetime",
    "datetime": "load_datetime",
    "conductor": "driver_name",
    "driver": "driver_name",
    "combustible": "fuel_type",
    "tipo_combustible": "fuel_type",
    "estacion": "station",
    "surtidor": "station",
    "precio_litro": "cost_per_liter",
    "precio": "cost_per_liter",
    "costo_total": "total_cost",
    "total": "total_cost",
    "odometro": "odometer_km",
    "km": "odometer_km",
    "observaciones": "notes",
}

_CSV_INJECTION_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_", regex=False)
    return df.rename(columns=COLUMN_ALIASES)


def sanitize_string_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Neutraliza CSV injection en columnas de texto prefijando con apóstrofe."""
    str_cols = df.select_dtypes(include="object").columns
    for col in str_cols:
        df[col] = df[col].apply(_escape_csv_injection)
    return df


def _escape_csv_injection(value: object) -> object:
    if isinstance(value, str) and value.startswith(_CSV_INJECTION_PREFIXES):
        return "'" + value
    return value


def validate_liters(df: pd.DataFrame) -> tuple[pd.Series, list[dict]]:
    """
    Retorna (valid_mask, issues).
    NO modifica df — opera sobre una copia de la columna liters.
    """
    issues: list[dict] = []
    liters_numeric = pd.to_numeric(df["liters"], errors="coerce")

    non_numeric = liters_numeric.isna()
    for idx in df.index[non_numeric]:
        issues.append(_issue(df, idx, "Litros no numérico"))

    # Una sola máscara combinada — evita dos bucles separados
    out_of_range = (liters_numeric < settings.min_liters) | (liters_numeric > settings.max_liters)
    for idx in df.index[~non_numeric & out_of_range]:
        issues.append(_issue(
            df, idx,
            f"Litros fuera de rango ({settings.min_liters}–{settings.max_liters})",
            liters_override=float(liters_numeric.at[idx]),
        ))

    valid_mask = ~non_numeric & ~out_of_range
    return valid_mask, issues


def detect_duplicates(df: pd.DataFrame) -> tuple[pd.Series, list[dict]]:
    """Detecta duplicados dentro del CSV (vehicle_id + load_datetime + liters)."""
    issues: list[dict] = []
    dup_keys = ["vehicle_id", "load_datetime", "liters"]
    duplicated = df.duplicated(subset=dup_keys, keep="first")

    for idx in df.index[duplicated]:
        issues.append(_issue(df, idx, "Registro duplicado (mismo vehículo, fecha y litros)"))

    return duplicated, issues


def detect_out_of_hours(df: pd.DataFrame) -> tuple[pd.Series, list[dict]]:
    """
    Detecta cargas fuera del horario configurado.
    Asume que load_datetime ya es datetime64 (parseado por el caller).
    """
    issues: list[dict] = []
    hours = df["load_datetime"].dt.hour  # sin re-parsear: ya es datetime64
    out = (hours < settings.allowed_hour_start) | (hours >= settings.allowed_hour_end)

    for idx in df.index[out]:
        issues.append(_issue(
            df, idx,
            f"Carga fuera de horario permitido "
            f"({settings.allowed_hour_start}:00–{settings.allowed_hour_end}:00)",
        ))

    return out, issues


def _issue(
    df: pd.DataFrame,
    idx: int,
    message: str,
    liters_override: float | None = None,
) -> dict:
    raw_liters = df.at[idx, "liters"]
    liters_val: float
    if liters_override is not None:
        liters_val = liters_override
    else:
        try:
            liters_val = float(raw_liters)
        except (ValueError, TypeError):
            liters_val = 0.0

    return {
        "row": int(idx) + 2,  # +1 base-1, +1 fila de encabezado
        "vehicle_id": str(df.at[idx, "vehicle_id"]),
        "load_datetime": str(df.at[idx, "load_datetime"]),
        "liters": liters_val,
        "issue": message,
    }
