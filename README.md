# RuleForge

RuleForge is a visual tool for building, testing, and debugging business rules without burying them inside complicated application code.

A user can define inputs, create rules, run realistic scenarios, see exactly why a result happened, find conflicts, generate edge-case tests, and export the finished rules as Python, JavaScript, or JSON.

The main system is deterministic, which means the same inputs always produce the same results. AI is not required for the rule engine, analysis tools, test generator, execution trace, or exports.

## The problem

Businesses rely on rules for things like discounts, refunds, shipping, employee permissions, subscriptions, and approvals. Those rules are often spread across documents, spreadsheets, employee instructions, and source code.

That can cause problems such as:

- two policies producing different answers for the same situation;
- conditions that can never be reached;
- an update breaking a rule that used to work;
- employees being unable to explain why a decision was made;
- developers having to translate unclear written policies into code.

RuleForge puts those rules in one place where they can be edited, tested, explained, and exported.

## What RuleForge can do

- **Create typed inputs:** Supports numbers, text, true/false values, dates, and selection lists.
- **Build rules visually:** Add conditions, choose whether all or any must match, set priorities, and define actions.
- **Run decisions consistently:** The deterministic engine processes rules in a predictable order.
- **Explain every result:** The execution trace shows which conditions passed, which rules ran, and how each output changed.
- **Find rule problems:** Detects duplicate rules, impossible conditions, missing fields, contradictory outcomes, unused inputs, and dependency cycles.
- **Generate test cases:** Creates default, boundary, nearby-invalid, and pairwise scenarios from the rules themselves.
- **Prevent old bugs from returning:** Saved regression cases can be rerun after a project changes.
- **Measure rule coverage:** Shows which rules were reached by the test suite.
- **Export finished projects:** Download a project as standalone Python, JavaScript, or JSON.
- **Start with templates:** Includes examples for shipping and discounts, refunds, and employee access control.
- **Work across devices:** The interface is responsive and includes keyboard navigation, visible focus states, screen-reader support, strong contrast, and reduced-motion support.

## Quick start on macOS

### Easy method

1. Install Python 3.11 or newer.
2. Open Terminal.
3. Move into the RuleForge folder.
4. Run:

```bash
chmod +x start.command
./start.command
```

5. Open `http://127.0.0.1:8000` in your browser.

The start script creates a virtual environment, installs the required packages, and launches the app.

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

## Running the tests

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

To generate a coverage report:

```bash
pytest --cov=app --cov-report=term-missing --cov-report=html
```

## Docker

```bash
docker compose up --build
```

Then open `http://127.0.0.1:8000`.

## Configuration

| Variable | Default | What it controls |
|---|---|---|
| `DATABASE_URL` | Local SQLite database | The SQLAlchemy database connection |
| `PORT` | `8000` in deployment scripts | The port used by the web server |

SQLite is a simple choice for local development. PostgreSQL is recommended when the app is deployed across multiple server instances.

## How rule priority works

RuleForge processes lower-priority rules first. Higher-priority rules run later, so they can override general defaults.

For example:

1. Priority 10 sets `shipping_cost = 8`.
2. Priority 100 gives premium customers free shipping.
3. Priority 200 sets oversized shipping to `18`.

An oversized order ends with a shipping cost of `18` because that rule has the highest priority.

When two matching rules at the same priority try to set different values on the same output, RuleForge reports a conflict.

## Supported conditions

RuleForge currently supports:

`eq`, `neq`, `gt`, `gte`, `lt`, `lte`, `contains`, `not_contains`, `starts_with`, `ends_with`, `in`, `not_in`, `is_true`, `is_false`, `exists`, `not_exists`, `before`, `after`, `between`, and `regex`.

## Supported actions

- `set`
- `append`
- `increment`
- `decrement`
- `multiply`

Actions can use direct values. The JSON and API formats also support copying a value from another field.

## Project structure

```text
ruleforge/
├── app/
│   ├── core/
│   │   ├── analyzer.py       # Finds conflicts and structural issues
│   │   ├── engine.py         # Validates and executes rules
│   │   ├── exporter.py       # Creates Python, JavaScript, and JSON exports
│   │   ├── generator.py      # Generates and runs test cases
│   │   └── types.py          # Handles data types and operations
│   ├── static/               # Frontend JavaScript and CSS
│   ├── templates/            # Main HTML interface
│   ├── database.py           # Database configuration
│   ├── main.py               # FastAPI application and routes
│   ├── models.py             # Database models
│   ├── schemas.py            # Request and response validation
│   └── templates_data.py     # Built-in example projects
├── tests/                    # Unit, integration, API, export, and UI tests
├── docs/                     # Architecture and submission documentation
├── scripts/                  # Validation and benchmark scripts
├── Dockerfile
├── compose.yaml
├── render.yaml
├── pyproject.toml
└── run.py
```

## API documentation

When the app is running, interactive API documentation is available at:

- Swagger UI: `http://127.0.0.1:8000/api/docs`
- ReDoc: `http://127.0.0.1:8000/api/redoc`

The main endpoints are also described in [`docs/API.md`](docs/API.md).

## Security

RuleForge includes several protections:

- Data-changing JSON requests require an application-specific header.
- The app does not rely on cookie authentication, which reduces normal CSRF risk.
- Responses include content-security, clickjacking, MIME-sniffing, referrer, and permissions headers.
- Rule execution never uses Python `eval`, JavaScript `eval`, or other dynamic code execution.
- Exported code is downloaded instead of being executed on the server.
- Database queries use SQLAlchemy parameterization.

More details are available in [`docs/SECURITY.md`](docs/SECURITY.md).

## Scaling approach

The current version is intentionally small enough to finish and test during the hackathon, but its architecture supports future growth:

- the API is mostly stateless;
- the engine, analyzer, test generator, and exporter are separated into independent modules;
- large simulations and generated test suites can be moved to background workers;
- PostgreSQL can replace SQLite without rewriting the main application logic;
- project versions prevent users from silently overwriting one another’s changes;
- multiple API servers could run behind a load balancer;
- test-generation limits prevent uncontrolled combinations.

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) and [`docs/SCALING.md`](docs/SCALING.md) for the full design.

## More documentation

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

## Hackathon development

RuleForge was assembled during the official Blueprint Hackathon period. Open-source libraries and permitted AI tools were used to help with development, while the project’s features, structure, testing, documentation, and final submission were completed for this hackathon.

## License

RuleForge is available under the MIT License. See [`LICENSE`](LICENSE).
