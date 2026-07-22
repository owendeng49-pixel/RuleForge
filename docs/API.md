# API Reference

Full OpenAPI documentation is generated at `/api/docs` and `/api/redoc`.

## Project routes

### `GET /api/projects`

Returns all projects ordered by most recently updated.

### `POST /api/projects`

Creates a project. Requires `X-RuleForge-Request: 1`.

```json
{
  "name": "Refund Policy",
  "description": "Determines refund eligibility",
  "template": "refunds"
}
```

Templates: `blank`, `shipping`, `refunds`, `access`.

### `GET /api/projects/{project_id}`

Returns one complete project.

### `PUT /api/projects/{project_id}`

Saves the full project. Requires `X-RuleForge-Request: 1`. The supplied `version` must match the database version.

A stale write receives HTTP `409`.

### `DELETE /api/projects/{project_id}`

Deletes a project. Requires `X-RuleForge-Request: 1`.

## Verification routes

### `POST /api/projects/{project_id}/analyze`

Returns static-analysis findings, severity counts, a logic-health score, and system statistics.

### `POST /api/projects/{project_id}/execute`

```json
{
  "inputs": {
    "customer_type": "premium",
    "order_total": 45,
    "oversized": false
  },
  "initial_outputs": {}
}
```

Returns validated context, produced outputs, condition/action trace, fired rules, and runtime conflicts.

### `POST /api/projects/{project_id}/tests/generate?limit=60`

Generates and persists a test suite. Requires `X-RuleForge-Request: 1`. Limits range from 1 to 200.

### `POST /api/projects/{project_id}/tests/run`

Runs supplied tests, or the saved suite when `tests` is empty.

```json
{
  "tests": [
    {
      "id": "case-1",
      "name": "30-day boundary",
      "inputs": {"days_since_purchase": 30},
      "expected": {"refund_status": "approved"}
    }
  ]
}
```

## Export route

### `GET /api/projects/{project_id}/export?format=json|python|javascript`

Returns a downloadable file with a `Content-Disposition` filename.

## Operational routes

- `GET /health`
- `GET /api/docs`
- `GET /api/redoc`
