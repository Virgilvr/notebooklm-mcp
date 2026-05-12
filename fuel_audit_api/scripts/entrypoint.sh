#!/usr/bin/env bash
# Script de arranque para entornos sin docker compose (ej: Kubernetes, Railway, Render).
# Espera a que PostgreSQL esté disponible, aplica migraciones y lanza la API.
set -euo pipefail

# ── Colores ───────────────────────────────────────────────────────────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log()  { echo -e "${GREEN}[entrypoint]${NC} $*"; }
warn() { echo -e "${YELLOW}[entrypoint]${NC} $*"; }
die()  { echo -e "${RED}[entrypoint] ERROR:${NC} $*" >&2; exit 1; }

# ── Validar variables obligatorias ────────────────────────────────────────────
: "${DATABASE_URL:?Variable DATABASE_URL no definida}"

# ── Normalizar URL para asyncpg (pg check) ───────────────────────────────────
# Soporta: postgresql+asyncpg://, postgres://, postgresql://
# Extrae scheme+driver y reconstruye con "postgresql://"
_normalize_url() {
    local url="$1"
    local rest="${url#*://}"          # todo lo que sigue a ://
    echo "postgresql://${rest}"
}

PG_CHECK_URL="$(_normalize_url "$DATABASE_URL")"

# ── Esperar a PostgreSQL ──────────────────────────────────────────────────────
RETRIES="${DB_WAIT_RETRIES:-30}"
INTERVAL="${DB_WAIT_INTERVAL:-2}"

log "Esperando a PostgreSQL..."
for i in $(seq 1 "$RETRIES"); do
    if python - <<PYEOF 2>/dev/null
import asyncio, asyncpg, sys

async def check():
    try:
        conn = await asyncpg.connect("${PG_CHECK_URL}", timeout=5)
        await conn.close()
    except Exception:
        sys.exit(1)

asyncio.run(check())
PYEOF
    then
        log "PostgreSQL disponible (intento $i/$RETRIES)"
        break
    fi

    if [ "$i" -eq "$RETRIES" ]; then
        die "PostgreSQL no respondió después de $((RETRIES * INTERVAL)) segundos"
    fi

    warn "Esperando... ($i/$RETRIES)"
    sleep "$INTERVAL"
done

# ── Aplicar migraciones ───────────────────────────────────────────────────────
log "Aplicando migraciones Alembic..."
alembic upgrade head || die "Fallo en las migraciones — no se iniciará la API"
log "Migraciones aplicadas correctamente"

# ── Lanzar aplicación ─────────────────────────────────────────────────────────
WORKERS="${UVICORN_WORKERS:-2}"
PORT="${PORT:-8000}"

log "Iniciando Fuel Audit API en 0.0.0.0:${PORT} con ${WORKERS} worker(s)..."
exec uvicorn app.main:app \
    --host 0.0.0.0 \
    --port "$PORT" \
    --workers "$WORKERS" \
    --access-log \
    --log-level "${LOG_LEVEL:-info}"
