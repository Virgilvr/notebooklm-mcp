import io

import pytest
from httpx import AsyncClient

from tests.conftest import (
    DUPLICATE_CSV,
    INVALID_LITERS_CSV,
    OUT_OF_HOURS_CSV,
    VALID_CSV,
    csv_file,
)


@pytest.mark.asyncio
async def test_upload_valid_csv_returns_201(client: AsyncClient) -> None:
    response = await client.post("/fuel/upload", files=csv_file(VALID_CSV))
    assert response.status_code == 201


@pytest.mark.asyncio
async def test_upload_valid_csv_saves_all_rows(client: AsyncClient) -> None:
    response = await client.post("/fuel/upload", files=csv_file(VALID_CSV))
    data = response.json()
    assert data["saved"] == 2
    assert data["total_rows"] == 2
    assert data["invalid_liters"] == 0
    assert data["duplicates"] == 0
    assert data["out_of_hours"] == 0


@pytest.mark.asyncio
async def test_upload_returns_batch_id(client: AsyncClient) -> None:
    response = await client.post("/fuel/upload", files=csv_file(VALID_CSV))
    data = response.json()
    assert "batch_id" in data
    assert len(data["batch_id"]) == 36  # UUID v4


@pytest.mark.asyncio
async def test_upload_detects_duplicates(client: AsyncClient) -> None:
    response = await client.post("/fuel/upload", files=csv_file(DUPLICATE_CSV))
    data = response.json()
    assert data["duplicates"] == 1
    assert any("duplicado" in a["issue"].lower() for a in data["anomalies"])


@pytest.mark.asyncio
async def test_upload_detects_out_of_hours(client: AsyncClient) -> None:
    response = await client.post("/fuel/upload", files=csv_file(OUT_OF_HOURS_CSV))
    data = response.json()
    assert data["out_of_hours"] == 1
    assert any("horario" in a["issue"].lower() for a in data["anomalies"])


@pytest.mark.asyncio
async def test_upload_detects_invalid_liters(client: AsyncClient) -> None:
    response = await client.post("/fuel/upload", files=csv_file(INVALID_LITERS_CSV))
    data = response.json()
    assert data["invalid_liters"] == 2


@pytest.mark.asyncio
async def test_upload_rejects_non_csv_extension(client: AsyncClient) -> None:
    files = {"file": ("data.xlsx", io.BytesIO(b"fake"), "application/octet-stream")}
    response = await client.post("/fuel/upload", files=files)
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_upload_rejects_empty_file(client: AsyncClient) -> None:
    files = {"file": ("empty.csv", io.BytesIO(b""), "text/csv")}
    response = await client.post("/fuel/upload", files=files)
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_upload_rejects_missing_required_columns(client: AsyncClient) -> None:
    bad_csv = "columna_a,columna_b\n1,2\n"
    response = await client.post("/fuel/upload", files=csv_file(bad_csv))
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_upload_rejects_oversized_file(client: AsyncClient) -> None:
    big_content = b"a" * (11 * 1024 * 1024)  # 11 MB > 10 MB limit
    files = {"file": ("big.csv", io.BytesIO(big_content), "text/csv")}
    response = await client.post("/fuel/upload", files=files)
    assert response.status_code == 413


@pytest.mark.asyncio
async def test_upload_accepts_spanish_column_aliases(client: AsyncClient) -> None:
    es_csv = (
        "patente,conductor,litros,load_datetime\n"
        "ABC-123,Juan,45.5,2026-05-10 08:30:00\n"
    )
    response = await client.post("/fuel/upload", files=csv_file(es_csv))
    assert response.status_code == 201
    assert response.json()["saved"] == 1
