# 2–5 Minute Video Script

Target length: about 3 minutes 30 seconds.

## 0:00–0:25 — Problem

“Businesses run on rules: refund windows, discounts, shipping, approvals, and access. Those rules are often split across documents and code, so contradictions and edge cases are discovered only after they affect a real user. RuleForge turns those policies into deterministic logic that can be analyzed, tested, explained, and exported.”

## 0:25–1:05 — Create and edit

- Open the shipping template.
- Show typed inputs.
- Open one rule and point out conditions, priority, then actions, and else actions.
- Show the logic map.

Narration: “Inputs are typed and validated. Rules run in priority order, with high-priority exceptions overriding lower-priority defaults.”

## 1:05–1:35 — Static analysis

- Open Analysis.
- Run it.
- Show the equal-priority discount conflict.
- Briefly mention unreachable rules and dependency cycles.

Narration: “RuleForge analyzes the entire system before a customer hits an edge case. It detects overlapping contradictory outcomes, impossible conditions, duplicates, unknown fields, and dependency cycles.”

## 1:35–2:10 — Explainable simulation

- Open Simulator.
- Use an employee with `WELCOME10`.
- Run the scenario.
- Expand trace entries.

Narration: “The engine does not return a black-box answer. Every condition and action is recorded, including the value before and after each write. Same-priority conflicts are shown at runtime.”

## 2:10–2:45 — Testing

- Generate tests.
- Point out boundary and pairwise categories.
- Capture baselines.
- Change a rule value.
- Run tests and show a failure.

Narration: “Test cases are generated from actual thresholds and input types. Captured outputs become regression expectations, so a policy change immediately shows what behavior changed.”

## 2:45–3:10 — Export

- Preview Python.
- Preview JavaScript.
- Download one format.

Narration: “The verified policy is portable. RuleForge generates a standalone evaluator rather than locking the logic inside the app.”

## 3:10–3:35 — Technical explanation

Show architecture slide or repository.

“The backend is FastAPI with SQLAlchemy. The core is a deterministic interpreter, a constraint-based analyzer, a dependency graph cycle detector, a bounded pairwise test generator, and code generators. The interface is responsive and keyboard accessible. The repository includes unit, integration, API, export, and accessibility-contract tests plus Docker deployment.”

## Closing

“RuleForge turns business rules from uncertain prose into explainable software that can be proven before it is deployed.”
