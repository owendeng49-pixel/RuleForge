# Testing Strategy

RuleForge includes automated tests across five layers.

## 1. Rule-engine unit tests

Coverage includes:

- required values and type coercion;
- selection validation;
- all/any and nested condition groups;
- priority ordering;
- every action operation;
- field-copy actions;
- dates, ranges, regular expressions, and membership;
- same-priority runtime conflicts.

## 2. Static-analysis tests

Coverage includes:

- impossible numeric ranges;
- duplicate rules;
- unknown and unused fields;
- overlapping contradictory outcomes;
- non-overlapping rules;
- dependency cycles;
- clean-project health scores.

## 3. Generator and regression tests

Coverage includes:

- numeric threshold neighbors;
- date adjacency;
- suite limits and deduplication;
- observed, passed, failed, and invalid statuses;
- fired-rule coverage.

## 4. API integration tests

Coverage includes:

- project CRUD;
- stale-version rejection;
- request-header checks;
- analysis, execution, generation, and test routes;
- export downloads;
- security headers;
- health endpoint.

## 5. Frontend contract tests

Coverage includes:

- required accessibility landmarks;
- live regions and native dialogs;
- absence of inline event handlers;
- JavaScript syntax checking;
- focus and reduced-motion CSS contracts.

## Commands

```bash
pytest
pytest --cov=app --cov-report=term-missing
```

## Manual acceptance checklist

1. Create each template.
2. Add, edit, disable, copy, and delete rules.
3. Add every input type.
4. Run valid and invalid simulations.
5. Verify condition and action traces.
6. Run analysis on a clean project and conflicting project.
7. Generate tests, capture baselines, change a rule, and confirm a regression fails.
8. Preview and download every export.
9. Navigate the app using only a keyboard.
10. Test narrow mobile widths and both themes.
