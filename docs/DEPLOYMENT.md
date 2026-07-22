# Deployment

## Local production-style run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn run:app --host 0.0.0.0 --port 8000
```

## Docker

```bash
docker build -t ruleforge .
docker run --rm -p 8000:8000 -v ruleforge-data:/data -e DATABASE_URL=sqlite:////data/ruleforge.db ruleforge
```

## Docker Compose

```bash
docker compose up --build
```

## Render

1. Push the repository to GitHub.
2. Create a Render Blueprint from `render.yaml`.
3. Deploy.
4. Verify `/health` returns `{"status":"ok","service":"ruleforge"}`.

The included Blueprint creates a Docker web service and a managed PostgreSQL database, then injects the private database connection string through `DATABASE_URL`.

## PostgreSQL

Install production requirements and provide a SQLAlchemy URL:

```bash
export DATABASE_URL='postgresql+psycopg://user:password@host:5432/ruleforge'
uvicorn run:app --host 0.0.0.0 --port 8000
```

## Deployment validation

```bash
python scripts/validate_project.py
curl -fsS http://127.0.0.1:8000/health
```
