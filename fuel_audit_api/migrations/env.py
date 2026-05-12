import asyncio
import os
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# ── Inyectar URL desde variable de entorno ────────────────────────────────────
# Esto resuelve dos problemas:
# 1. alembic.ini no contiene credenciales reales (está en VCS)
# 2. En Docker, DATABASE_URL apunta al servicio 'postgres', no a localhost
_env_url = os.environ.get("DATABASE_URL", "")
if _env_url:
    # asyncpg no es válido para el engine síncrono que usa Alembic internamente;
    # se normaliza el scheme a "postgresql" independientemente del driver.
    _sync_url = _env_url.split("+")[0].replace("postgres:", "postgresql:") + \
                "://" + _env_url.split("://", 1)[-1]
    config.set_main_option("sqlalchemy.url", _sync_url)
elif not config.get_main_option("sqlalchemy.url", fallback=None):
    raise RuntimeError(
        "Alembic necesita DATABASE_URL en el entorno o sqlalchemy.url en alembic.ini"
    )

from app.database import Base  # noqa: E402
from app.models import FuelRecord, AuditLog  # noqa: E402, F401

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
