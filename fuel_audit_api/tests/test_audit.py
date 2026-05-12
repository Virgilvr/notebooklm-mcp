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
async def test_audit_summary_structure(client: AsyncClient) -> None:
    response = await client.get("/fuel/audit/summary")
    assert response.status_code == 200
    data = response.json()
    expected_keys = {
        "total_records",
        "valid_records",
        "invalid_liters_count",
        "duplicates_count",
        "out_of_hours_count",
        "total_liters",
        "records_by_vehicle",
        "recent_batches",
    }
    assert expected_keys <= set(data.keys())


@pytest.mark.asyncio
async def test_audit_summary_counts_after_upload(client: AsyncClient) -> None:
    await client.post("/fuel/upload", files=csv_file(VALID_CSV))
    response = await client.get("/fuel/audit/summary")
    data = response.json()
    assert data["total_records"] >= 2
    assert data["total_liters"] >= 75.5  # 45.5 + 30.0


@pytest.mark.asyncio
async def test_invalid_liters_endpoint(client: AsyncClient) -> None:
    await client.post("/fuel/upload", files=csv_file(INVALID_LITERS_CSV))
    response = await client.get("/fuel/audit/invalid-liters")
    assert response.status_code == 200
    records = response.json()
    assert len(records) >= 2
    for rec in records:
        assert rec["is_valid"] is False


@pytest.mark.asyncio
async def test_invalid_liters_pagination(client: AsyncClient) -> None:
    response = await client.get("/fuel/audit/invalid-liters?limit=1&skip=0")
    assert response.status_code == 200
    assert len(response.json()) <= 1


@pytest.mark.asyncio
async def test_duplicates_endpoint(client: AsyncClient) -> None:
    await client.post("/fuel/upload", files=csv_file(DUPLICATE_CSV))
    response = await client.get("/fuel/audit/duplicates")
    assert response.status_code == 200
    groups = response.json()
    assert len(groups) >= 1
    for group in groups:
        assert "vehicle_id" in group
        assert "record_ids" in group
        assert group["count"] >= 1


@pytest.mark.asyncio
async def test_out_of_hours_endpoint(client: AsyncClient) -> None:
    await client.post("/fuel/upload", files=csv_file(OUT_OF_HOURS_CSV))
    response = await client.get("/fuel/audit/out-of-hours")
    assert response.status_code == 200
    records = response.json()
    assert len(records) >= 1
    for rec in records:
        assert rec["is_out_of_hours"] is True


@pytest.mark.asyncio
async def test_only_anomalies_filter(client: AsyncClient) -> None:
    await client.post("/fuel/upload", files=csv_file(INVALID_LITERS_CSV))
    response = await client.get("/fuel/records?only_anomalies=true")
    assert response.status_code == 200
    records = response.json()
    for rec in records:
        has_anomaly = (
            not rec["is_valid"]
            or rec["is_duplicate"]
            or rec["is_out_of_hours"]
        )
        assert has_anomaly
