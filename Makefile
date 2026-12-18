-include .env

ENABLE_GPU ?= 0

COMPOSE_FILES := -f docker-compose.yaml
ifeq ($(ENABLE_GPU),1)
COMPOSE_FILES += -f docker-compose.gpu.yaml
endif

DC := sudo docker compose $(COMPOSE_FILES)

.PHONY: help setup start stop restart logs status pull-models backup restore

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "} {printf "  %-14s %s\n", $$1, $$2}'

setup: ## Check prerequisites and create data folders
	ENABLE_GPU="$(ENABLE_GPU)" uv run ./scripts/setup.py

start: ## Start the stack (models are pulled on first start)
	$(DC) up -d

stop: ## Stop and remove the containers (data is kept)
	$(DC) down

restart: ## Restart the containers
	$(DC) restart

logs: ## Follow the container logs
	$(DC) logs -f

status: ## Show container status
	$(DC) ps

pull-models: ## Pull HOUSE_MODEL and CODE_MODEL (installed models are skipped)
	$(DC) run --rm ollama-init

backup: ## Archive Open WebUI data into backups/
	uv run ./scripts/backup.py

restore: ## Restore Open WebUI data: make restore FILE=backups/<archive>
	uv ./scripts/restore.py "$(FILE)"
