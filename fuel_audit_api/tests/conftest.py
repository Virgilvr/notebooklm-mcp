"""
Fixtures compartidas para la suite de tests.

Requiere DATABASE_URL en el entorno (apunta a una BD de test vacía).
La BD se crea/destruye por sesión; cada test obtiene una sesión
que hace rollback al terminar — los tests son independientes entre sí.
"""
import io
import os

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database import Base, get_db
from app.main import app

# ── Engine de test ────────────────────────────────────────────────────────────

TEST_DB_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+asyncpg://test_user:test_password@localhost:5432/test_fuel_audit",
)

_test_engine = create_async_engine(TEST_DB_URL, echo=False)
_TestSession = async_sessionmaker(_test_engine, expire_on_commit=False)


# ── Esquema ───────────────────────────────────────────────────────────────────

@pytest_asyncio.fixture(scope="session", autouse=True)
async def create_schema() -> None:  # type: ignore[misc]
    async with _test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield  # type: ignore[misc]
    async with _test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await _test_engine.dispose()


# ── Sesión aislada por test ───────────────────────────────────────────────────

@pytest_asyncio.fixture
async def db() -> AsyncSession:  # type: ignore[misc]
    async with _TestSession() as session:
        yield session
        await session.rollback()


# ── Cliente HTTP con override de DB ──────────────────────────────────────────

@pytest_asyncio.fixture
async def client(db: AsyncSession) -> AsyncClient:  # type: ignore[misc]
    async def _override_get_db() -> AsyncSession:  # type: ignore[misc]
        yield db

    app.dependency_overrides[get_db] = _override_get_db
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac
    app.dependency_overrides.clear()


# ── Helpers de datos ──────────────────────────────────────────────────────────

VALID_CSV = (
    "vehicle_id,driver_name,liters,fuel_type,load_datetime\n"
    "ABC-123,Juan Pérez,45.5,Diesel,2026-05-10 08:30:00\n"
    "XYZ-456,María González,30.0,Nafta,2026-05-11 09:00:00\n"
)

DUPLICATE_CSV = (
    "vehicle_id,driver_name,liters,fuel_type,load_datetime\n"
    "ABC-123,Juan Pérez,45.5,Diesel,2026-05-10 08:30:00\n"
    "ABC-123,Juan Pérez,45.5,Diesel,2026-05-10 08:30:00\n"  # duplicado
)

OUT_OF_HOURS_CSV = (
    "vehicle_id,driver_name,liters,fuel_type,load_datetime\n"
    "ABC-123,Juan Pérez,45.5,Diesel,2026-05-10 02:30:00\n"  # 2am
)

INVALID_LITERS_CSV = (
    "vehicle_id,driver_name,liters,fuel_type,load_datetime\n"
    "ABC-123,Juan Pérez,600.0,Diesel,2026-05-10 08:30:00\n"  # > 500 litros
    "XYZ-456,María González,0.1,Nafta,2026-05-11 09:00:00\n"  # < 1 litro
)


def csv_file(content: str, filename: str = "test.csv") -> dict:  # type: ignore[type-arg]
    """Helper: devuelve el dict de files para httpx multipart."""
    return {"file": (filename, io.BytesIO(content.encode()), "text/csv")}
