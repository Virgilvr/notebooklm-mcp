import pytest
from httpx import AsyncClient

from tests.conftest import VALID_CSV, csv_file


@pytest.mark.asyncio
async def test_list_records_empty(client: AsyncClient) -> None:
    response = await client.get("/fuel/records")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_list_records_after_upload(client: AsyncClient) -> None:
    await client.post("/fuel/upload", files=csv_file(VALID_CSV))
    response = await client.get("/fuel/records")
    assert response.status_code == 200
    assert len(response.json()) >= 2


@pytest.mark.asyncio
async def test_get_record_by_id(client: AsyncClient) -> None:
    upload = await client.post("/fuel/upload", files=csv_file(VALID_CSV))
    batch_id = upload.json()["batch_id"]

    records = await client.get(f"/fuel/records?batch_id={batch_id}")
    first_id = records.json()[0]["id"]

    response = await client.get(f"/fuel/records/{first_id}")
    assert response.status_code == 200
    assert response.json()["id"] == first_id


@pytest.mark.asyncio
async def test_get_record_not_found(client: AsyncClient) -> None:
    response = await client.get("/fuel/records/999999999")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_filter_by_vehicle_id(client: AsyncClient) -> None:
    await client.post("/fuel/upload", files=csv_file(VALID_CSV))
    response = await client.get("/fuel/records?vehicle_id=ABC-123")
    assert response.status_code == 200
    for record in response.json():
        assert record["vehicle_id"] == "ABC-123"


@pytest.mark.asyncio
async def test_filter_by_batch_id(client: AsyncClient) -> None:
    upload = await client.post("/fuel/upload", files=csv_file(VALID_CSV))
    batch_id = upload.json()["batch_id"]

    response = await client.get(f"/fuel/records?batch_id={batch_id}")
    assert response.status_code == 200
    for record in response.json():
        assert record["batch_id"] == batch_id


@pytest.mark.asyncio
async def test_pagination_limit(client: AsyncClient) -> None:
    await client.post("/fuel/upload", files=csv_file(VALID_CSV))
    response = await client.get("/fuel/records?limit=1")
    assert response.status_code == 200
    assert len(response.json()) <= 1


@pytest.mark.asyncio
async def test_delete_record(client: AsyncClient) -> None:
    upload = await client.post("/fuel/upload", files=csv_file(VALID_CSV))
    batch_id = upload.json()["batch_id"]
    records = await client.get(f"/fuel/records?batch_id={batch_id}")
    record_id = records.json()[0]["id"]

    delete = await client.delete(f"/fuel/records/{record_id}")
    assert delete.status_code == 204

    get = await client.get(f"/fuel/records/{record_id}")
    assert get.status_code == 404


@pytest.mark.asyncio
async def test_delete_record_not_found(client: AsyncClient) -> None:
    response = await client.delete("/fuel/records/999999999")
    assert response.status_code == 404
