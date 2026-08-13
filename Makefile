SHELL := /usr/bin/env bash
GATEWAY_PY := $(if $(wildcard gateway/.venv/bin/python),gateway/.venv/bin/python,gateway/.venv/Scripts/python.exe)
RECEIVER_PY := $(if $(wildcard receiver/.venv/bin/python),receiver/.venv/bin/python,receiver/.venv/Scripts/python.exe)

.PHONY: setup up down logs test lint format typecheck mock verify

setup:
	./scripts/bootstrap-dev.sh

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f

test:
	cd gateway && ../$(GATEWAY_PY) -m pytest
	cd receiver && ../$(RECEIVER_PY) -m pytest

lint:
	cd gateway && ../$(GATEWAY_PY) -m ruff check .
	cd receiver && ../$(RECEIVER_PY) -m ruff check .

format:
	cd gateway && ../$(GATEWAY_PY) -m ruff format .
	cd receiver && ../$(RECEIVER_PY) -m ruff format .

typecheck:
	cd gateway && ../$(GATEWAY_PY) -m mypy src tests
	cd receiver && ../$(RECEIVER_PY) -m mypy src tests

mock:
	cd receiver && MQTT_HOST=localhost ../receiver/.venv/bin/python -m demsys_receiver.mock_publisher

verify:
	./scripts/verify-stack.sh
