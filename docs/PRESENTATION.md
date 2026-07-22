# Presentation Structure

## Slide 1 — RuleForge

**Turn policies into software you can prove works.**

One sentence: RuleForge is a visual business-logic studio for building, analyzing, testing, explaining, and exporting decision rules.

## Slide 2 — Problem

Businesses depend on rules for refunds, discounts, access, approvals, eligibility, and pricing. Those rules are spread across documents and code.

Consequences:

- contradictory outcomes;
- hidden edge cases;
- policy/code mismatch;
- unexplained automated decisions;
- regressions after policy changes.

## Slide 3 — Solution

Show the seven-step user flow:

1. typed inputs;
2. rule authoring;
3. logic map;
4. static analysis;
5. scenario simulation;
6. generated regression tests;
7. portable code export.

## Slide 4 — What is original

RuleForge is not only a rule builder. It combines:

- static structural checks;
- execution-level explanations;
- boundary/pairwise test generation;
- captured regression expectations;
- standalone Python and JavaScript generation.

## Slide 5 — Technical architecture

Use the diagram from `docs/ARCHITECTURE.md`.

Explain:

- FastAPI and Pydantic;
- SQLAlchemy project persistence;
- deterministic interpreter;
- constraint analysis;
- dependency graph DFS;
- bounded combinatorial generation;
- accessible vanilla frontend.

## Slide 6 — Reliability and testing

Show the test terminal output.

Mention:

- engine unit tests;
- analyzer tests;
- generator/regression tests;
- API integration tests;
- UI/accessibility contract tests;
- generated export compilation.

## Slide 7 — Scalability

- stateless API;
- PostgreSQL-ready database layer;
- worker-ready pure modules;
- cached analysis by project version;
- bounded test generation;
- containerized deployment.

## Slide 8 — Impact and expansion

Use cases:

- shipping and discounts;
- refunds;
- employee access;
- appointment eligibility;
- school or tournament qualification;
- insurance or loan prechecks;
- game rules.

Future additions should be labeled clearly as future work, such as natural-language import, team permissions, and audit history.
