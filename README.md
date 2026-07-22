# RuleForge

**RuleForge is a visual business-logic studio that turns policies into deterministic, explainable, and testable software.**

Users define typed inputs, create priority-ordered rules, simulate decisions, inspect every condition and action, detect structural problems, generate edge cases, capture regression expectations, and export standalone Python, JavaScript, or JSON.

RuleForge does not require AI. Its core rule engine, analyzer, test generator, execution trace, and code exporters are deterministic and implemented in this repository.

## Why this project exists

Important policies are often scattered across documents, spreadsheets, employee knowledge, and application code. That creates predictable failures:

- two rules assign different results to the same situation;
- a condition can never be true;
- a policy change silently breaks an older case;
- business users cannot explain why software made a decision;
- developers receive vague prose instead of executable requirements.

RuleForge creates one inspectable system for authoring, checking, running, and exporting those rules.

## Major features

- **Typed input studio:** number, text, boolean, date, and selection inputs with validation and defaults.
- **Rule editor:** conditions, all/any matching, priorities, enabled states, then actions, and else actions.
- **Deterministic execution engine:** priority-ordered rules, stateful outputs, multiple action operations, and reproducible results.
- **Execution debugger:** condition-level pass/fail details, action before/after values, fired rules, and runtime conflicts.
- **Static analysis:** unreachable rules, duplicate rules, unknown fields, unsupported operators/actions, overlapping contradictory outcomes, unused inputs, and rule dependency cycles.
- **Automated test generation:** default, boundary, invalid-adjacent, and pairwise scenarios created from the actual rule definitions.
- **Regression suite:** capture current outputs as expectations, rerun cases, inspect differences, and measure rule coverage.
- **Portable exports:** standalone Python, standalone JavaScript ES module, and complete project JSON.
- **Project templates:** shipping and discounts, refund eligibility, and employee access control.
- **Accessible responsive interface:** keyboard-operable tabs and dialogs, visible focus, semantic tables and forms, live status regions, strong contrast, reduced-motion handling, and mobile navigation.
- **Deployment support:** Docker, Docker Compose, a Render web-and-PostgreSQL Blueprint, health endpoint, environment-based databases, and CI.

## Quick start on macOS

### Easiest method

1. Install Python 3.11 or newer.
2. Open Terminal.
3. Move into the RuleForge folder.
4. Run:

```bash
chmod +x start.command
./start.command
```

5. Open `http://127.0.0.1:8000`.

The script creates a virtual environment, installs dependencies, and starts the app.

### Manual method

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn run:app --reload --host 127.0.0.1 --port 8000
```

## Windows

Double-click `start.bat`, or run:

```powershell
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn run:app --reload --host 127.0.0.1 --port 8000
```

## Linux

```bash
chmod +x start.sh
./start.sh
```

## Run the test suite

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

Coverage report:

```bash
pytest --cov=app --cov-report=term-missing --cov-report=html
```

## Docker

```bash
docker compose up --build
```

Open `http://127.0.0.1:8000`.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///.../ruleforge.db` | SQLAlchemy database URL |
| `PORT` | `8000` in deployment scripts | HTTP port |

SQLite works for local development and a single deployed instance. For multiple API instances, use PostgreSQL and a shared database.

## Rule execution semantics

Rules are sorted from the lowest priority to the highest priority. Higher-priority rules execute later, so they can intentionally override lower-priority defaults.

Example:

1. priority 10 sets `shipping_cost = 8`;
2. priority 100 sets `shipping_cost = 0` for premium customers;
3. priority 200 sets `shipping_cost = 18` for oversized items.

The oversized policy wins because it has the highest priority.

When two matching rules at the **same priority** write different values to the same target, RuleForge reports a runtime conflict and static-analysis error.

## Supported operators

`eq`, `neq`, `gt`, `gte`, `lt`, `lte`, `contains`, `not_contains`, `starts_with`, `ends_with`, `in`, `not_in`, `is_true`, `is_false`, `exists`, `not_exists`, `before`, `after`, `between`, and `regex`.

## Supported actions

- `set`
- `append`
- `increment`
- `decrement`
- `multiply`

Actions can use literal values. The engine also supports copying a value from another field through the JSON/API rule format.

## Project layout

```text
ruleforge/
├── app/
│   ├── core/
│   │   ├── analyzer.py       # Static analysis and dependency graph checks
│   │   ├── engine.py         # Validation, comparison, execution, and trace
│   │   ├── exporter.py       # JSON, Python, and JavaScript generation
│   │   ├── generator.py      # Boundary/pairwise test generation and runner
│   │   └── types.py          # Types, coercion, and supported operations
│   ├── static/               # Accessible frontend CSS and JavaScript
│   ├── templates/            # Main application shell
│   ├── database.py           # SQLAlchemy setup
│   ├── main.py               # FastAPI app and API routes
│   ├── models.py             # Persistent project model
│   ├── schemas.py            # API validation models
│   └── templates_data.py     # Built-in project templates
├── tests/                    # Unit, integration, API, export, and UI contracts
├── docs/                     # Architecture, rule format, accessibility, etc.
├── scripts/                  # Benchmark and project validation scripts
├── Dockerfile
├── compose.yaml
├── render.yaml
├── pyproject.toml
└── run.py
```

## API

Interactive API documentation is available while the app is running:

- Swagger UI: `http://127.0.0.1:8000/api/docs`
- ReDoc: `http://127.0.0.1:8000/api/redoc`

The main endpoints are documented in [`docs/API.md`](docs/API.md).

## Security decisions

- JSON mutation requests require an application-specific header.
- The app does not use cookie authentication, reducing conventional CSRF exposure.
- Responses include CSP, clickjacking, MIME-sniffing, referrer, and permissions headers.
- Rule evaluation never uses Python `eval`, JavaScript `eval`, or dynamic code execution.
- Generated code is returned as a download; it is not executed by the server.
- Database writes use SQLAlchemy parameterization.

See [`docs/SECURITY.md`](docs/SECURITY.md).

## Scalability strategy

The current application is deliberately compact, but the boundaries are designed for growth:

- the API is stateless except for database access;
- the engine, analyzer, generator, and exporter are pure modules;
- simulation and test generation can move to background workers;
- SQLAlchemy allows PostgreSQL without replacing repository logic;
- projects are versioned to prevent silent concurrent overwrites;
- API routes can sit behind a load balancer;
- generated test suites have explicit limits to prevent unbounded combinations.

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) and [`docs/SCALING.md`](docs/SCALING.md).

## Documentation index

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)
- [`docs/API.md`](docs/API.md)
- [`docs/RULE_FORMAT.md`](docs/RULE_FORMAT.md)
- [`docs/TESTING.md`](docs/TESTING.md)
- [`docs/ACCESSIBILITY.md`](docs/ACCESSIBILITY.md)
- [`docs/SECURITY.md`](docs/SECURITY.md)
- [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md)
- [`docs/SCALING.md`](docs/SCALING.md)
- [`docs/RUBRIC_MAP.md`](docs/RUBRIC_MAP.md)
- [`docs/PRESENTATION.md`](docs/PRESENTATION.md)
- [`docs/VIDEO_SCRIPT.md`](docs/VIDEO_SCRIPT.md)
- [`docs/SUBMISSION_CHECKLIST.md`](docs/SUBMISSION_CHECKLIST.md)
- [`docs/VALIDATION_REPORT.md`](docs/VALIDATION_REPORT.md)

## Important hackathon timing note

Use this repository only in a way permitted by the event rules. If the hackathon has not started, treat this as planning/reference material and write the submitted implementation during the official timeframe. Do not misrepresent when code was created.

## License

MIT. See [`LICENSE`](LICENSE).
