from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture()
def client():
    app = create_app("sqlite:///:memory:")
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def project(client):
    response = client.post(
        "/api/projects",
        headers={"X-RuleForge-Request": "1"},
        json={"name": "Test Project", "description": "Test decisions", "template": "shipping"},
    )
    assert response.status_code == 201
    return response.json()
