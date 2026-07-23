# Blueprint rubric map

This is an evidence guide, not a promise of a score.

## Technical achievement

### Innovation and creativity

- Combines visual rule authoring, explainable execution, static analysis, generated edge cases, regression baselines, and code export in one project.
- The main value comes from a deterministic engine rather than a generic chat interface.

### Technical complexity

- Typed rule interpreter and priority semantics
- Constraint checks for unreachable rules
- Overlap-based conflict detection
- Dependency graph cycle detection
- Bounded boundary and pairwise test generation
- Regression comparison and rule coverage
- Multi-language code generation
- Optimistic concurrency

### Scalability

- Stateless FastAPI routes
- PostgreSQL-ready SQLAlchemy layer
- Pure core modules that can move to worker processes
- Bounded combinatorial generation
- Docker deployment and health checks

## Implementation

### Code quality

Core responsibilities are split between engine, analyzer, generator, exporter, API, persistence, and browser modules. Python uses type hints and tests exercise each boundary.

### Documentation

The repository includes setup, architecture, rule schema, testing, accessibility, security, deployment, presentation, video, and submission material.

### System architecture

Show `ARCHITECTURE.md` and explain why the browser does not duplicate the execution engine.

## User experience

### Interface design

- Responsive dashboard
- Light and dark themes
- Project templates
- Clear rule cards, logic map, findings, traces, and test results

### Accessibility

Show keyboard navigation, focus indicators, native dialogs, screen-reader status messages, form labels, contrast, and reduced-motion handling.

### User flow

Create project → define inputs → build rules → analyze → simulate → generate/capture/run tests → export.

## Project completion

### Feature completeness

Only present implemented features. Do not promise unfinished collaboration or natural-language import as current functionality.

### Testing

Show the passing terminal output and describe the unit, integration, export, and UI-contract layers.

### Deployment

Show the live URL, `/health`, Dockerfile, Render Blueprint, database persistence, and repeatable setup.
