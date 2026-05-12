from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.routers import fuel_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    await init_db()
    yield


app = FastAPI(
    title="Fuel Audit API",
    description=(
        "API para auditoría de consumo de combustible. "
        "Permite cargar CSV, validar litros, detectar duplicados y "
        "cargas fuera de horario, y persistir todo en PostgreSQL."
    ),
    version="1.1.0",
    lifespan=lifespan,
)

# CORS configurable via CORS_ORIGINS en .env — no usar ["*"] en producción
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)

app.include_router(fuel_router)


@app.get("/health", tags=["Sistema"])
async def health() -> dict:
    return {"status": "ok", "service": "fuel-audit-api", "version": app.version}
