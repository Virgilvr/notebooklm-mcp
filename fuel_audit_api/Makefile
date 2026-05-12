# ──────────────────────────────────────────────────────────────────────────────
# Fuel Audit API — Makefile
# Uso: make <target>
# ──────────────────────────────────────────────────────────────────────────────

.DEFAULT_GOAL := help
.PHONY: help build up down restart logs shell db-shell migrate migrate-create \
        migrate-history migrate-downgrade test lint format clean prune \
        upload-sample dev

COMPOSE     := docker compose
API_SVC     := api
DB_SVC      := postgres
MIGRATE_SVC := migrate
ENV_FILE    := .env

# ── Colores ───────────────────────────────────────────────────────────────────
BOLD  := \033[1m
RESET := \033[0m
CYAN  := \033[36m

# ── Ayuda ─────────────────────────────────────────────────────────────────────
help:
	@echo ""
	@echo "$(BOLD)Fuel Audit API$(RESET)"
	@echo ""
	@echo "$(CYAN)Setup$(RESET)"
	@echo "  make setup          Copia .env.example → .env (si no existe)"
	@echo "  make build          Construye las imágenes Docker"
	@echo ""
	@echo "$(CYAN)Ciclo de vida$(RESET)"
	@echo "  make up             Levanta todos los servicios"
	@echo "  make dev            Levanta servicios + pgAdmin (perfil dev)"
	@echo "  make down           Detiene y elimina los contenedores"
	@echo "  make restart        Reinicia la API"
	@echo "  make logs           Muestra logs en tiempo real"
	@echo "  make logs-api       Logs solo de la API"
	@echo "  make logs-db        Logs solo de PostgreSQL"
	@echo ""
	@echo "$(CYAN)Base de datos$(RESET)"
	@echo "  make migrate        Aplica migraciones pendientes"
	@echo "  make migrate-create msg='descripcion'  Genera nueva migración"
	@echo "  make migrate-history                   Historial de migraciones"
	@echo "  make migrate-downgrade rev=<rev>        Revierte a revisión"
	@echo "  make db-shell       Abre psql en el contenedor de PostgreSQL"
	@echo ""
	@echo "$(CYAN)Desarrollo$(RESET)"
	@echo "  make shell          Shell dentro del contenedor de la API"
	@echo "  make lint           Ejecuta ruff (linter)"
	@echo "  make format         Formatea código con ruff"
	@echo "  make test           Ejecuta pytest"
	@echo "  make upload-sample  Sube sample_data.csv a la API local"
	@echo ""
	@echo "$(CYAN)Limpieza$(RESET)"
	@echo "  make clean          Elimina contenedores, redes y volúmenes"
	@echo "  make prune          Limpieza completa de Docker (imágenes huérfanas)"
	@echo ""

# ── Setup ─────────────────────────────────────────────────────────────────────
setup:
	@if [ ! -f $(ENV_FILE) ]; then \
	    cp .env.example $(ENV_FILE); \
	    echo "✔  .env creado desde .env.example — ajusta las variables antes de continuar"; \
	else \
	    echo "ℹ  .env ya existe, no se sobreescribió"; \
	fi

# ── Build ─────────────────────────────────────────────────────────────────────
# build NO depende de setup para evitar que CI cree un .env silencioso
# con credenciales de ejemplo y continúe el build sin error.
build:
	@test -f $(ENV_FILE) || { echo "❌  Falta .env — ejecutar: make setup"; exit 1; }
	$(COMPOSE) build --no-cache

# ── Ciclo de vida ─────────────────────────────────────────────────────────────
up:
	@test -f $(ENV_FILE) || { echo "❌  Falta .env — ejecutar: make setup"; exit 1; }
	$(COMPOSE) up -d --remove-orphans

dev:
	@test -f $(ENV_FILE) || { echo "❌  Falta .env — ejecutar: make setup"; exit 1; }
	$(COMPOSE) --profile dev up -d --remove-orphans

down:
	$(COMPOSE) down

restart:
	$(COMPOSE) restart $(API_SVC)

logs:
	$(COMPOSE) logs -f

logs-api:
	$(COMPOSE) logs -f $(API_SVC)

logs-db:
	$(COMPOSE) logs -f $(DB_SVC)

# ── Migraciones ───────────────────────────────────────────────────────────────
migrate:
	$(COMPOSE) run --rm $(MIGRATE_SVC) alembic upgrade head

migrate-create:
ifndef msg
	$(error Uso: make migrate-create msg='descripcion de la migracion')
endif
	$(COMPOSE) run --rm $(API_SVC) alembic revision --autogenerate -m "$(msg)"

migrate-history:
	$(COMPOSE) run --rm $(API_SVC) alembic history --verbose

migrate-downgrade:
ifndef rev
	$(error Uso: make migrate-downgrade rev=<revision_id o -1>)
endif
	$(COMPOSE) run --rm $(API_SVC) alembic downgrade '$(rev)'

# ── Shells ────────────────────────────────────────────────────────────────────
shell:
	$(COMPOSE) exec $(API_SVC) /bin/bash

db-shell:
	$(COMPOSE) exec $(DB_SVC) psql -U $${POSTGRES_USER:-fuel_user} -d $${POSTGRES_DB:-fuel_audit}

# ── Calidad de código ─────────────────────────────────────────────────────────
lint:
	$(COMPOSE) run --rm $(API_SVC) ruff check app/

format:
	$(COMPOSE) run --rm $(API_SVC) ruff format app/

test:
	$(COMPOSE) run --rm $(API_SVC) pytest -v

# ── Prueba rápida ─────────────────────────────────────────────────────────────
upload-sample:
	@echo "Subiendo sample_data.csv a http://localhost:$${API_PORT:-8000}/fuel/upload ..."
	curl -s -X POST \
	    "http://localhost:$${API_PORT:-8000}/fuel/upload" \
	    -F "file=@sample_data.csv" \
	    | python3 -m json.tool

# ── Limpieza ──────────────────────────────────────────────────────────────────
clean:
	$(COMPOSE) down -v --remove-orphans
	@echo "✔  Contenedores, redes y volúmenes eliminados"

prune: clean
	docker image prune -f
	docker builder prune -f
	@echo "✔  Imágenes y caché de build limpiados"
