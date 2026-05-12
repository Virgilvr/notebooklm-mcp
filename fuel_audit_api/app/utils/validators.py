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


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")
    df = df.rename(columns=COLUMN_ALIASES)
    return df


def validate_liters(df: pd.DataFrame) -> tuple[pd.Series, list[dict]]:
    issues: list[dict] = []
    mask = pd.Series(True, index=df.index)

    non_numeric = pd.to_numeric(df["liters"], errors="coerce").isna()
    for idx in df[non_numeric].index:
        issues.append({
            "row": int(idx) + 2,
            "vehicle_id": str(df.at[idx, "vehicle_id"]),
            "load_datetime": str(df.at[idx, "load_datetime"]),
            "liters": 0.0,
            "issue": "Litros no numérico",
        })
    mask &= ~non_numeric

    df["liters"] = pd.to_numeric(df["liters"], errors="coerce")

    too_low = df["liters"] < settings.min_liters
    too_high = df["liters"] > settings.max_liters

    for idx in df[mask & too_low].index:
        issues.append({
            "row": int(idx) + 2,
            "vehicle_id": str(df.at[idx, "vehicle_id"]),
            "load_datetime": str(df.at[idx, "load_datetime"]),
            "liters": float(df.at[idx, "liters"]),
            "issue": f"Litros fuera de rango ({settings.min_liters}–{settings.max_liters})",
        })

    for idx in df[mask & too_high].index:
        issues.append({
            "row": int(idx) + 2,
            "vehicle_id": str(df.at[idx, "vehicle_id"]),
            "load_datetime": str(df.at[idx, "load_datetime"]),
            "liters": float(df.at[idx, "liters"]),
            "issue": f"Litros fuera de rango ({settings.min_liters}–{settings.max_liters})",
        })

    valid_mask = mask & ~too_low & ~too_high
    return valid_mask, issues


def detect_duplicates(df: pd.DataFrame) -> tuple[pd.Series, list[dict]]:
    issues: list[dict] = []
    dup_keys = ["vehicle_id", "load_datetime", "liters"]
    duplicated = df.duplicated(subset=dup_keys, keep="first")

    for idx in df[duplicated].index:
        issues.append({
            "row": int(idx) + 2,
            "vehicle_id": str(df.at[idx, "vehicle_id"]),
            "load_datetime": str(df.at[idx, "load_datetime"]),
            "liters": float(df.at[idx, "liters"]),
            "issue": "Registro duplicado (mismo vehículo, fecha y litros)",
        })

    return duplicated, issues


def detect_out_of_hours(df: pd.DataFrame) -> tuple[pd.Series, list[dict]]:
    issues: list[dict] = []

    hours = pd.to_datetime(df["load_datetime"], errors="coerce").dt.hour
    out = (hours < settings.allowed_hour_start) | (hours >= settings.allowed_hour_end)

    for idx in df[out].index:
        issues.append({
            "row": int(idx) + 2,
            "vehicle_id": str(df.at[idx, "vehicle_id"]),
            "load_datetime": str(df.at[idx, "load_datetime"]),
            "liters": float(df.at[idx, "liters"]),
            "issue": (
                f"Carga fuera de horario permitido "
                f"({settings.allowed_hour_start}:00–{settings.allowed_hour_end}:00)"
            ),
        })

    return out, issues
