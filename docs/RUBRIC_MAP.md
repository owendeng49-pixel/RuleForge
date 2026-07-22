# Blueprint Rubric Mapping

This document identifies evidence to show judges. It is not a promise of a particular score.

## Technical Achievement

### Innovation and Creativity

- Policies become executable and verifiable in one tool.
- Static analysis is combined with generated boundary tests and code export.
- Results are explainable at condition and action level.
- Core value does not depend on a generic chatbot.

### Technical Complexity

- deterministic interpreter;
- recursive condition evaluator;
- interval/equality constraint analysis;
- overlap detection;
- dependency graph and cycle detection;
- bounded pairwise test generation;
- regression comparison and rule coverage;
- multi-language code generation;
- optimistic concurrency.

### Scalability

- stateless API architecture;
- SQLAlchemy database abstraction;
- PostgreSQL path;
- independent pure core modules suitable for workers;
- explicit complexity and combinatorial controls;
- Docker and health checks.

## Implementation

### Code Quality

- core logic separated by responsibility;
- type hints and dataclasses;
- shared helpers;
- no duplicated execution implementation in the UI;
- consistent rule schema.

### Documentation

- README setup and feature guide;
- architecture and data flow;
- API reference;
- rule-format specification;
- security, accessibility, testing, scaling, and deployment documents;
- presentation and video materials.

### System Architecture

Show `docs/ARCHITECTURE.md` and explain the browser/API/persistence/core boundaries.

## User Experience

### Interface Design

- unified design system;
- polished light/dark themes;
- responsive dashboard;
- visual logic map;
- readable execution traces, findings, and test results.

### Accessibility

Show keyboard navigation, focus indicators, skip link, form labels, native dialogs, live regions, reduced motion, and the form-based alternative to the visual map.

### User Flow

1. create project or choose template;
2. define typed inputs;
3. create rules;
4. analyze;
5. simulate;
6. generate/capture/run tests;
7. export.

## Project Completion

### Feature Completeness

Do not promise extra features in the presentation. Present the implemented flow above as the complete version.

### Testing

Show the passing test output and explain each test layer from `docs/TESTING.md`.

### Deployment

Show the live URL, `/health`, Dockerfile, Compose file, and repeatable setup.

## Video

- Problem statement: scattered policies create contradictions and unexplained decisions.
- Solution: one deterministic studio to build, analyze, test, trace, and export rules.
- Technical explanation: interpreter, static analyzer, graph cycle detection, generator, API architecture.
