from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(fuel_router)


@app.get("/health", tags=["Sistema"])
async def health() -> dict:
    return {"status": "ok", "service": "fuel-audit-api"}
