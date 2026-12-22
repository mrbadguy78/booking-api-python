SHELL := /bin/sh

# One Compose project per checkout path. Override with COMPOSE_PROJECT_NAME.
COMPOSE_PROJECT_NAME ?= booking-$(shell pwd -P | cksum | cut -d ' ' -f 1)
export COMPOSE_PROJECT_NAME

# Take TEST literally: no Make expansion, and no shell interpolation below.
override TEST := $(value TEST)
export TEST

COMPOSE := docker compose
WAIT := --wait --wait-timeout 120
RUN_TESTS := $(COMPOSE) run --rm -T tests
RUN_TOOL := $(COMPOSE) run --rm -T --no-deps tests

.PHONY: project-name build build-tests test-db setup up migrate seed \
	test test-unit test-integration test-scoped lint analyse check smoke down clean

project-name:
	@printf '%s\n' "$$COMPOSE_PROJECT_NAME"

build:
	$(COMPOSE) build api

build-tests:
	$(COMPOSE) build tests

test-db: build-tests
	$(COMPOSE) up -d $(WAIT) test-db

setup: build build-tests migrate seed

up: build
	$(COMPOSE) up -d $(WAIT) api
	@printf 'API: http://%s\n' "$$($(COMPOSE) port api 8000)"

migrate: build
	$(COMPOSE) up -d $(WAIT) db
	$(COMPOSE) run --rm -T api alembic upgrade head

seed: build
	$(COMPOSE) up -d $(WAIT) db
	$(COMPOSE) run --rm -T api python -m app.seed

test: test-db
	$(RUN_TESTS) pytest

test-unit: build-tests
	$(RUN_TOOL) pytest tests/unit

test-integration: test-db
	$(RUN_TESTS) pytest tests --ignore=tests/unit

# The selector is checked before the test database is started.
test-scoped: build-tests
	@$(RUN_TOOL) python scripts/run_scoped.py --validate-only "$$TEST"
	@$(COMPOSE) up -d $(WAIT) test-db
	@$(RUN_TESTS) python scripts/run_scoped.py "$$TEST"

lint: build-tests
	$(RUN_TOOL) ruff check .
	$(RUN_TOOL) ruff format --check .

analyse: build-tests
	$(RUN_TOOL) mypy

check: lint analyse test

smoke:
	$(COMPOSE) exec -T api python scripts/smoke.py

# Containers and networks go; the development database volume stays.
down:
	$(COMPOSE) --profile test down --remove-orphans

# Also removes this project's volume and locally built images.
clean:
	$(COMPOSE) --profile test down --remove-orphans --volumes --rmi local
