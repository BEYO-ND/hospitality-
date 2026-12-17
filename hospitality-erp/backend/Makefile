.PHONY: install migrate test lint cov run worker openapi

install:
	.venv/bin/pip install -e '.[dev]'

migrate:
	.venv/bin/alembic upgrade head

test:
	.venv/bin/pytest -q

lint:
	.venv/bin/ruff check app tests migrations

cov:
	.venv/bin/pytest -q --cov=app --cov-report=term

run:
	.venv/bin/uvicorn app.main:app --reload

worker:
	.venv/bin/celery -A app.worker.celery_app worker --loglevel=info

openapi:
	.venv/bin/python -m app.cli export-openapi
