"""Unit tests para las funciones de validación (sin base de datos)."""
import pandas as pd
import pytest

from app.utils.validators import (
    detect_duplicates,
    detect_out_of_hours,
    normalize_columns,
    sanitize_string_columns,
    validate_liters,
)


def _make_df(**kwargs: list) -> pd.DataFrame:  # type: ignore[type-arg]
    base = {
        "vehicle_id": kwargs.get("vehicle_id", ["ABC-123"]),
        "liters": kwargs.get("liters", [45.5]),
        "load_datetime": pd.to_datetime(
            kwargs.get("load_datetime", ["2026-05-10 08:30:00"])
        ),
    }
    return pd.DataFrame(base)


# ── normalize_columns ─────────────────────────────────────────────────────────

@pytest.mark.unit
def test_normalize_renames_spanish_aliases() -> None:
    df = pd.DataFrame({"patente": ["ABC"], "litros": [10.0], "fecha_carga": ["2026-01-01"]})
    result = normalize_columns(df)
    assert "vehicle_id" in result.columns
    assert "liters" in result.columns
    assert "load_datetime" in result.columns


@pytest.mark.unit
def test_normalize_strips_spaces_in_headers() -> None:
    df = pd.DataFrame({" vehicle_id ": ["ABC"], " liters ": [10.0], " load_datetime ": ["2026-01-01"]})
    result = normalize_columns(df)
    assert "vehicle_id" in result.columns


@pytest.mark.unit
def test_normalize_does_not_mutate_original() -> None:
    df = pd.DataFrame({"patente": ["ABC"], "litros": [10.0], "fecha": ["2026-01-01"]})
    original_cols = list(df.columns)
    normalize_columns(df)
    assert list(df.columns) == original_cols


# ── validate_liters ───────────────────────────────────────────────────────────

@pytest.mark.unit
def test_validate_liters_valid_range() -> None:
    df = _make_df(liters=[1.0, 250.0, 500.0])
    mask, issues = validate_liters(df)
    assert mask.all()
    assert issues == []


@pytest.mark.unit
def test_validate_liters_below_minimum() -> None:
    df = _make_df(liters=[0.5], vehicle_id=["X"], load_datetime=["2026-05-10 08:00:00"])
    mask, issues = validate_liters(df)
    assert not mask.any()
    assert len(issues) == 1
    assert "rango" in issues[0]["issue"].lower()


@pytest.mark.unit
def test_validate_liters_above_maximum() -> None:
    df = _make_df(liters=[600.0], vehicle_id=["X"], load_datetime=["2026-05-10 08:00:00"])
    mask, issues = validate_liters(df)
    assert not mask.any()
    assert len(issues) == 1


@pytest.mark.unit
def test_validate_liters_non_numeric() -> None:
    df = _make_df(liters=["DIEZ"], vehicle_id=["X"], load_datetime=["2026-05-10 08:00:00"])
    mask, issues = validate_liters(df)
    assert not mask.any()
    assert "no numérico" in issues[0]["issue"].lower()


@pytest.mark.unit
def test_validate_liters_does_not_mutate_input() -> None:
    df = _make_df(liters=[45.5])
    original_val = df["liters"].iloc[0]
    validate_liters(df)
    assert df["liters"].iloc[0] == original_val


# ── detect_duplicates ─────────────────────────────────────────────────────────

@pytest.mark.unit
def test_detect_duplicates_no_duplicates() -> None:
    df = _make_df(
        vehicle_id=["A", "B"],
        liters=[10.0, 20.0],
        load_datetime=["2026-05-10 08:00:00", "2026-05-10 09:00:00"],
    )
    dup_mask, issues = detect_duplicates(df)
    assert not dup_mask.any()
    assert issues == []


@pytest.mark.unit
def test_detect_duplicates_finds_duplicate() -> None:
    df = _make_df(
        vehicle_id=["A", "A"],
        liters=[10.0, 10.0],
        load_datetime=["2026-05-10 08:00:00", "2026-05-10 08:00:00"],
    )
    dup_mask, issues = detect_duplicates(df)
    assert dup_mask.sum() == 1  # solo el segundo es marcado
    assert len(issues) == 1


# ── detect_out_of_hours ───────────────────────────────────────────────────────

@pytest.mark.unit
def test_detect_out_of_hours_within_window() -> None:
    df = _make_df(load_datetime=["2026-05-10 12:00:00"])
    ooh_mask, issues = detect_out_of_hours(df)
    assert not ooh_mask.any()
    assert issues == []


@pytest.mark.unit
def test_detect_out_of_hours_before_start() -> None:
    df = _make_df(load_datetime=["2026-05-10 03:00:00"])
    ooh_mask, issues = detect_out_of_hours(df)
    assert ooh_mask.any()
    assert "horario" in issues[0]["issue"].lower()


@pytest.mark.unit
def test_detect_out_of_hours_after_end() -> None:
    df = _make_df(load_datetime=["2026-05-10 22:00:00"])
    ooh_mask, issues = detect_out_of_hours(df)
    assert ooh_mask.any()


# ── sanitize_string_columns ───────────────────────────────────────────────────

@pytest.mark.unit
def test_sanitize_neutralizes_formula() -> None:
    df = pd.DataFrame({"notes": ["=CMD('rm -rf /')"]})
    result = sanitize_string_columns(df)
    assert result["notes"].iloc[0].startswith("'")


@pytest.mark.unit
def test_sanitize_leaves_normal_strings_untouched() -> None:
    df = pd.DataFrame({"notes": ["Carga normal"]})
    result = sanitize_string_columns(df)
    assert result["notes"].iloc[0] == "Carga normal"
