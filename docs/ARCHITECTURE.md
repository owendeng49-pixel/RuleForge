# Architecture

## Goals

RuleForge is designed around five requirements:

1. deterministic decisions;
2. complete explanations;
3. independently testable modules;
4. a clear path from local SQLite to distributed deployment;
5. no dependence on AI or third-party services for core behavior.

## Component diagram

```mermaid
flowchart LR
    Browser[Accessible browser UI]
    API[FastAPI application]
    Projects[Project service]
    Engine[Rule engine]
    Analyzer[Static analyzer]
    Generator[Test generator]
    Exporter[Code exporter]
    DB[(SQLite / PostgreSQL)]

    Browser -->|JSON over HTTP| API
    API --> Projects
    Projects --> DB
    API --> Engine
    API --> Analyzer
    API --> Generator
    API --> Exporter
    Generator --> Engine
```

## Module responsibilities

### Frontend

`app/static/js/app.js` owns UI state, API requests, dialogs, project editing, simulation rendering, test management, and exports. It does not evaluate rules itself. This prevents the browser and backend from producing different decisions.

`app/static/css/styles.css` contains the design system, responsive layouts, focus treatment, reduced-motion behavior, and light/dark themes.

### API layer

`app/main.py` handles:

- project CRUD;
- optimistic concurrency using project versions;
- request validation with Pydantic;
- engine/analyzer/generator/exporter routing;
- security headers;
- health and OpenAPI endpoints.

### Persistence

Projects are persisted as a relational row with JSON-serialized rule artifacts. This keeps the schema stable while the rule format evolves. The `version` column prevents one browser session from silently overwriting a newer update.

For a larger system, input definitions, rules, test cases, audit events, and project memberships can be normalized into separate tables without changing the engine contracts.

### Core engine

`app/core/engine.py` is a deterministic interpreter:

1. validate and coerce typed inputs;
2. merge optional initial outputs;
3. sort enabled rules by ascending priority;
4. evaluate conditions against the current context;
5. apply then/else actions;
6. record condition and action traces;
7. identify same-priority contradictory writes;
8. return outputs, context, trace, and conflicts.

No dynamic language evaluation is used.

### Static analyzer

`app/core/analyzer.py` performs structural checks without running a specific scenario:

- builds constraints from conjunctive conditions;
- identifies impossible intervals and contradictory equality constraints;
- normalizes rules for duplicate detection;
- estimates condition overlap between rules;
- detects conflicting assignments;
- constructs a writer-to-reader dependency graph;
- runs depth-first search to detect cycles;
- checks unknown fields, operations, and unused inputs.

### Test generator

`app/core/generator.py` extracts candidate values from input types and rule thresholds. It creates:

- a default case;
- one-field boundary cases;
- date-adjacent cases;
- boolean and selection alternatives;
- limited pairwise combinations.

The explicit suite size limit prevents combinatorial explosion.

### Exporter

`app/core/exporter.py` produces:

- full project JSON;
- a standalone Python evaluator;
- a standalone JavaScript ES module.

The exported evaluators preserve RuleForge priority and condition semantics.

## Data flow

```mermaid
sequenceDiagram
    participant User
    participant UI
    participant API
    participant DB
    participant Engine

    User->>UI: Edit inputs and rules
    UI->>API: PUT project with version
    API->>DB: Compare and increment version
    DB-->>API: Updated project
    API-->>UI: Saved version
    User->>UI: Run scenario
    UI->>API: POST typed values
    API->>DB: Read current project
    API->>Engine: Execute values and rules
    Engine-->>API: Outputs, trace, conflicts
    API-->>UI: Explainable result
```

## Reliability boundaries

- Core functions accept plain dictionaries and lists, making them easy to unit-test.
- The browser never mutates the database directly.
- Project saves are version-checked.
- Generated cases are bounded.
- Malformed inputs return validation errors instead of partial execution.
- Disabled rules are excluded consistently from execution and analysis.
