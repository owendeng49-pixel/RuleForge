.PHONY: install dev test coverage validate run docker

install:
	python -m pip install -r requirements.txt

dev:
	python -m pip install -r requirements-dev.txt

run:
	uvicorn run:app --reload --host 127.0.0.1 --port 8000

test:
	pytest

coverage:
	pytest --cov=app --cov-report=term-missing --cov-report=html

validate:
	python scripts/validate_project.py

docker:
	docker compose up --build
