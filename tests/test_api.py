from __future__ import annotations


def test_home_and_security_headers(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "RuleForge" in response.text
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in response.headers["Content-Security-Policy"]


def test_health(client):
    assert client.get("/health").json() == {"status": "ok", "service": "ruleforge"}


def test_mutations_require_application_header(client):
    response = client.post("/api/projects", json={"name": "No header", "description": "", "template": "blank"})
    assert response.status_code == 400


def test_project_crud_and_version_conflict(client, project):
    project_id = project["id"]
    listing = client.get("/api/projects").json()
    assert any(item["id"] == project_id for item in listing)

    payload = {**project, "name": "Renamed"}
    response = client.put(f"/api/projects/{project_id}", headers={"X-RuleForge-Request": "1"}, json=payload)
    assert response.status_code == 200
    updated = response.json()
    assert updated["name"] == "Renamed"
    assert updated["version"] == project["version"] + 1

    stale = client.put(f"/api/projects/{project_id}", headers={"X-RuleForge-Request": "1"}, json=payload)
    assert stale.status_code == 409

    deleted = client.delete(f"/api/projects/{project_id}", headers={"X-RuleForge-Request": "1"})
    assert deleted.status_code == 204
    assert client.get(f"/api/projects/{project_id}").status_code == 404


def test_analysis_execution_and_tests(client, project):
    project_id = project["id"]
    analysis = client.post(f"/api/projects/{project_id}/analyze").json()
    assert analysis["summary"]["error"] >= 1

    execution = client.post(f"/api/projects/{project_id}/execute", json={"inputs": {"customer_type": "premium", "order_total": 45, "oversized": False, "coupon": ""}, "initial_outputs": {}}).json()
    assert execution["ok"] is True
    assert execution["outputs"]["shipping_cost"] == 0

    generated = client.post(f"/api/projects/{project_id}/tests/generate?limit=12", headers={"X-RuleForge-Request": "1"}, json={}).json()
    assert generated["count"] == 12
    run = client.post(f"/api/projects/{project_id}/tests/run", json={"tests": generated["tests"]}).json()
    assert len(run["results"]) == 12
    assert 0 <= run["rule_coverage"] <= 100


def test_exports(client, project):
    project_id = project["id"]
    python_export = client.get(f"/api/projects/{project_id}/export?format=python")
    assert python_export.status_code == 200
    assert "attachment" in python_export.headers["Content-Disposition"]
    compile(python_export.text, "ruleforge_rules.py", "exec")

    json_export = client.get(f"/api/projects/{project_id}/export?format=json")
    assert json_export.json()["id"] == project_id


def test_demo_endpoint(client):
    response = client.post("/api/demo", headers={"X-RuleForge-Request": "1"}, json={})
    assert response.status_code == 201
    assert response.json()["name"] == "Shipping & Discount Policy"
    assert len(response.json()["rules"]) == 5
