-- Script de inicialización ejecutado por PostgreSQL al crear el contenedor.
-- Solo corre la primera vez (cuando el volumen postgres_data está vacío).
-- Las migraciones de esquema las maneja Alembic, no este archivo.

-- Extensiones útiles
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";

-- Configuración de timezone por defecto para la base de datos
ALTER DATABASE fuel_audit SET timezone TO 'UTC';

-- Rol de solo lectura para reportes/BI (opcional)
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
