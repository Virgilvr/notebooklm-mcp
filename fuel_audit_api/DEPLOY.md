# Guía de despliegue — Fuel Audit API

## Requisitos previos

| Herramienta | Versión mínima |
|-------------|---------------|
| Docker      | 24.x           |
| Docker Compose | 2.20.x      |
| make        | cualquiera     |
| curl        | cualquiera (para pruebas) |

---

## Despliegue local (desarrollo)

### 1. Clonar y configurar el entorno

```bash
cd fuel_audit_api
make setup          # Genera .env desde .env.example
```

Editar `.env` y cambiar **al menos** `POSTGRES_PASSWORD`:

```bash
# .env
POSTGRES_PASSWORD=mi_contraseña_segura
```

### 2. Construir imágenes

```bash
make build
```

### 3. Levantar servicios

```bash
make up             # Solo API + PostgreSQL
# o
make dev            # API + PostgreSQL + pgAdmin en http://localhost:5050
```

Las migraciones se aplican automáticamente mediante el servicio `migrate`
antes de que la API arranque.

### 4. Verificar que todo funciona

```bash
# Health check
curl http://localhost:8000/health

# Subir el CSV de ejemplo
make upload-sample

# Ver registros guardados
curl http://localhost:8000/fuel/records | python3 -m json.tool

# Resumen de auditoría
curl http://localhost:8000/audit/summary | python3 -m json.tool

# Documentación interactiva
open http://localhost:8000/docs
```

### 5. Comandos útiles del ciclo de vida

```bash
make logs           # Logs de todos los servicios
make logs-api       # Solo logs de la API
make restart        # Reiniciar la API sin bajar la DB
make down           # Detener todo
make clean          # Eliminar contenedores + volúmenes (borra datos)
```

---

## Gestión de migraciones

```bash
# Aplicar todas las migraciones pendientes
make migrate

# Crear una nueva migración (autogenera desde los modelos)
make migrate-create msg="add column cost_currency to fuel_records"

# Ver historial
make migrate-history

# Revertir la última migración
make migrate-downgrade rev=-1

# Revertir a una revisión específica
make migrate-downgrade rev=0001
```

---

## Despliegue en producción

### Variables de entorno obligatorias

| Variable | Descripción |
|----------|-------------|
| `POSTGRES_PASSWORD` | Contraseña de PostgreSQL — **nunca** dejar el valor de ejemplo |
| `DATABASE_URL` | URL de conexión completa si se usa DB externa |
| `CORS_ORIGINS` | Dominios autorizados separados por coma. Nunca `*` |

### Con `docker compose` en un VPS

```bash
# En el servidor
git clone <repo> && cd fuel_audit_api
cp .env.example .env
# Editar .env con valores de producción
nano .env

# Levantar (solo API + DB, sin pgAdmin)
docker compose up -d

# Ver estado
docker compose ps
docker compose logs -f api
```

### Con entrypoint.sh (Kubernetes / Railway / Render)

Para plataformas sin Compose, usar el script `scripts/entrypoint.sh`:

```dockerfile
# Al final del Dockerfile, reemplazar CMD con:
CMD ["/app/scripts/entrypoint.sh"]
```

El script:
1. Espera a que PostgreSQL acepte conexiones (30 reintentos × 2 s)
2. Aplica `alembic upgrade head`
3. Lanza `uvicorn` con los workers configurados

Variables adicionales para el script:

```bash
DB_WAIT_RETRIES=30    # intentos de conexión a la DB
DB_WAIT_INTERVAL=2    # segundos entre intentos
UVICORN_WORKERS=4     # workers para producción (recomendado: 2 × CPUs)
PORT=8000
LOG_LEVEL=info
```

### Detrás de un proxy inverso (nginx)

```nginx
upstream fuel_api {
    server 127.0.0.1:8000;
}

server {
    listen 443 ssl;
    server_name api.midominio.com;

    # Límite de tamaño para upload de CSV
    client_max_body_size 15M;

    location / {
        proxy_pass         http://fuel_api;
        proxy_set_header   Host $host;
        proxy_set_header   X-Real-IP $remote_addr;
        proxy_set_header   X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header   X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;
    }
}
```

---

## Estructura de servicios Docker

```
┌─────────────────────────────────────────────────────┐
│  Docker network: fuel_net                           │
│                                                     │
│  ┌──────────┐    healthy    ┌─────────┐             │
│  │ postgres │◄──────────────│ migrate │ (one-shot)  │
│  │  :5432   │               └─────────┘             │
│  └──────────┘                    │ completed        │
│       ▲                          ▼                  │
│       │              ┌───────────────────┐          │
│       └──────────────│       api         │          │
│                      │      :8000        │          │
│                      └───────────────────┘          │
│                                                     │
│  ┌──────────┐  (perfil: dev)                        │
│  │ pgadmin  │◄── postgres                           │
│  │  :5050   │                                       │
│  └──────────┘                                       │
└─────────────────────────────────────────────────────┘
```

## Endpoints de referencia rápida

| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET`  | `/health` | Estado del servicio |
| `POST` | `/fuel/upload` | Subir CSV |
| `GET`  | `/fuel/records` | Listar registros |
| `GET`  | `/fuel/records/{id}` | Registro por ID |
| `DELETE` | `/fuel/records/{id}` | Eliminar registro |
| `GET`  | `/fuel/audit/invalid-liters` | Litros inválidos |
| `GET`  | `/fuel/audit/duplicates` | Duplicados |
| `GET`  | `/fuel/audit/out-of-hours` | Fuera de horario |
| `GET`  | `/fuel/audit/summary` | Resumen global |

Documentación interactiva: `http://localhost:8000/docs`
