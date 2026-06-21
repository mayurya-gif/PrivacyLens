.PHONY: test setup-api dev dev-deps dev-full dev-api stop-api dev-web build-web docker-up

dev:
	./scripts/dev.sh

test:
	.venv/bin/pytest

setup-api:
	./scripts/setup-api.sh

dev-deps:
	./scripts/start-deps.sh

dev-full: dev-deps dev-api

dev-api:
	./scripts/run-api.sh

stop-api:
	./scripts/stop-api.sh

dev-web:
	npm --prefix web run dev

build-web:
	npm --prefix web run build

docker-up:
	docker compose up --build
