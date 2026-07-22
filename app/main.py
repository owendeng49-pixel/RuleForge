from __future__ import annotations

import json
import os
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from .core.analyzer import analyze_project
from .core.engine import execute_rules
from .core.exporter import export_project
from .core.generator import generate_tests, run_tests
from .database import Base, build_database
from .models import Project
from .schemas import ExecuteRequest, ProjectCreate, ProjectUpdate, TestsRequest
from .templates_data import get_template

BASE_DIR = Path(__file__).resolve().parent


def _loads(raw: str, fallback: Any) -> Any:
    try:
        return json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        return fallback


def serialize_project(project: Project) -> dict[str, Any]:
    return {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "inputs": _loads(project.inputs_json, []),
        "rules": _loads(project.rules_json, []),
        "tests": _loads(project.tests_json, []),
        "settings": _loads(project.settings_json, {}),
        "version": project.version,
        "created_at": project.created_at.isoformat(),
        "updated_at": project.updated_at.isoformat(),
    }


def require_app_request(x_ruleforge_request: str | None = Header(default=None)) -> None:
    if x_ruleforge_request != "1":
        raise HTTPException(status_code=400, detail="Missing application request header")


def create_app(database_url: str | None = None) -> FastAPI:
    db_url = database_url or os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR.parent / 'ruleforge.db'}")
    if db_url.startswith("postgresql://"):
        db_url = db_url.replace("postgresql://", "postgresql+psycopg://", 1)
    engine, session_factory = build_database(db_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        Base.metadata.create_all(bind=engine)
        yield
        engine.dispose()

    app = FastAPI(
        title="RuleForge",
        description="Visual business logic studio with static analysis, simulation, and automated testing.",
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url="/api/redoc",
    )
    app.state.engine = engine
    app.state.SessionLocal = session_factory
    app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
    templates = Jinja2Templates(directory=BASE_DIR / "templates")

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; img-src 'self' data:; "
            "connect-src 'self'; font-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        )
        return response

    def get_db(request: Request) -> Iterator[Session]:
        db = request.app.state.SessionLocal()
        try:
            yield db
        finally:
            db.close()

    def get_project(project_id: str, db: Session) -> Project:
        project = db.get(Project, project_id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        return project

    @app.get("/", response_class=HTMLResponse)
    def index(request: Request):
        return templates.TemplateResponse(request=request, name="index.html", context={"app_version": "1.0.0"})

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "ruleforge"}

    @app.get("/api/projects")
    def list_projects(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
        rows = db.scalars(select(Project).order_by(Project.updated_at.desc())).all()
        return [serialize_project(row) for row in rows]

    @app.post("/api/projects", dependencies=[Depends(require_app_request)], status_code=201)
    def create_project(payload: ProjectCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
        template = get_template(payload.template)
        now = datetime.now(timezone.utc)
        project = Project(
            id=str(uuid.uuid4()),
            name=payload.name.strip(),
            description=payload.description.strip(),
            inputs_json=json.dumps(template["inputs"]),
            rules_json=json.dumps(template["rules"]),
            tests_json=json.dumps(template["tests"]),
            settings_json=json.dumps(template["settings"]),
            version=1,
            created_at=now,
            updated_at=now,
        )
        db.add(project)
        db.commit()
        db.refresh(project)
        return serialize_project(project)

    @app.get("/api/projects/{project_id}")
    def read_project(project_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
        return serialize_project(get_project(project_id, db))

    @app.put("/api/projects/{project_id}", dependencies=[Depends(require_app_request)])
    def update_project(project_id: str, payload: ProjectUpdate, db: Session = Depends(get_db)) -> dict[str, Any]:
        project = get_project(project_id, db)
        if payload.version is not None and payload.version != project.version:
            raise HTTPException(status_code=409, detail="This project was modified elsewhere. Reload before saving.")
        project.name = payload.name.strip()
        project.description = payload.description.strip()
        project.inputs_json = json.dumps(payload.inputs)
        project.rules_json = json.dumps(payload.rules)
        project.tests_json = json.dumps(payload.tests)
        project.settings_json = json.dumps(payload.settings)
        project.version += 1
        project.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(project)
        return serialize_project(project)

    @app.delete("/api/projects/{project_id}", dependencies=[Depends(require_app_request)], status_code=204)
    def delete_project(project_id: str, db: Session = Depends(get_db)) -> Response:
        project = get_project(project_id, db)
        db.delete(project)
        db.commit()
        return Response(status_code=204)

    @app.post("/api/projects/{project_id}/analyze")
    def analyze(project_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
        project = serialize_project(get_project(project_id, db))
        return analyze_project(project["inputs"], project["rules"])

    @app.post("/api/projects/{project_id}/execute")
    def execute(project_id: str, payload: ExecuteRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
        project = serialize_project(get_project(project_id, db))
        return execute_rules(payload.inputs, project["inputs"], project["rules"], payload.initial_outputs)

    @app.post("/api/projects/{project_id}/tests/generate", dependencies=[Depends(require_app_request)])
    def create_generated_tests(
        project_id: str,
        limit: int = Query(default=60, ge=1, le=200),
        db: Session = Depends(get_db),
    ) -> dict[str, Any]:
        project_model = get_project(project_id, db)
        project = serialize_project(project_model)
        tests = generate_tests(project["inputs"], project["rules"], limit)
        project_model.tests_json = json.dumps(tests)
        project_model.version += 1
        project_model.updated_at = datetime.now(timezone.utc)
        db.commit()
        return {"tests": tests, "count": len(tests), "version": project_model.version}

    @app.post("/api/projects/{project_id}/tests/run")
    def execute_tests(project_id: str, payload: TestsRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
        project = serialize_project(get_project(project_id, db))
        tests = payload.tests or project["tests"]
        return run_tests(tests, project["inputs"], project["rules"])

    @app.get("/api/projects/{project_id}/export")
    def export(project_id: str, format: str = Query(default="json", pattern="^(json|python|javascript)$"), db: Session = Depends(get_db)):
        project = serialize_project(get_project(project_id, db))
        content, media_type, filename = export_project(project, format)
        return PlainTextResponse(
            content,
            media_type=media_type,
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    @app.post("/api/demo", dependencies=[Depends(require_app_request)], status_code=201)
    def create_demo(db: Session = Depends(get_db)) -> dict[str, Any]:
        template = get_template("shipping")
        now = datetime.now(timezone.utc)
        project = Project(
            id=str(uuid.uuid4()),
            name="Shipping & Discount Policy",
            description="A complete sample project demonstrating priorities, conflicts, simulation, analysis, and generated tests.",
            inputs_json=json.dumps(template["inputs"]),
            rules_json=json.dumps(template["rules"]),
            tests_json="[]",
            settings_json=json.dumps(template["settings"]),
            version=1,
            created_at=now,
            updated_at=now,
        )
        db.add(project)
        db.commit()
        db.refresh(project)
        return serialize_project(project)

    return app


app = create_app()
