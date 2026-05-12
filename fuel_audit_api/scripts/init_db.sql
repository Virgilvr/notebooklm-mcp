-- Script de inicialización ejecutado por PostgreSQL al crear el contenedor.
-- Solo corre la primera vez (cuando el volumen postgres_data está vacío).
-- Las migraciones de esquema las maneja Alembic, no este archivo.

-- Extensiones útiles
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";

-- Configuración de timezone: usar current_database() para ser agnóstico al nombre de la DB.
-- Evita hardcodear 'fuel_audit' cuando POSTGRES_DB es configurable.
DO $$
BEGIN
    EXECUTE format(
        'ALTER DATABASE %I SET timezone TO ''UTC''',
        current_database()
    );
END
$$;

-- Rol de solo lectura para reportes/BI.
-- Para usarlo: CREATE USER reporter WITH PASSWORD '...'; GRANT fuel_readonly TO reporter;
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'fuel_readonly') THEN
        CREATE ROLE fuel_readonly NOLOGIN;
    END IF;
END
$$;

GRANT CONNECT ON DATABASE fuel_audit TO fuel_readonly;
GRANT USAGE ON SCHEMA public TO fuel_readonly;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT ON TABLES TO fuel_readonly;
