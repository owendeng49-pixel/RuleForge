# Video script

Target length: about 3 minutes 30 seconds.

## 0:00–0:25 — Problem

“Businesses depend on rules for refunds, discounts, shipping, permissions, and approvals. Those rules are often split across documents and code, so contradictions and edge cases are discovered after they affect a real person. RuleForge puts the decision system in one place.”

## 0:25–1:00 — Build

Open the shipping template. Show typed inputs, one rule, its priority, conditions, and action.

“Rules are structured data, not hidden code. Lower-priority defaults run first, and higher-priority exceptions can override them.”

## 1:00–1:30 — Analyze

Run analysis and open the intentional discount conflict.

“The analyzer checks the whole policy before it runs. It finds conflicting outcomes, impossible conditions, duplicates, unknown fields, unused inputs, and dependency cycles.”

## 1:30–2:05 — Simulate

Run an employee with the `WELCOME10` coupon. Expand trace entries.

“The simulator records every condition and action, including values before and after each write. The result is explainable instead of being a black box.”

## 2:05–2:40 — Test

Generate tests, capture baselines, change a rule, and rerun.

“RuleForge creates boundary and pairwise scenarios from the actual policy. Captured outputs become a regression suite, so policy changes show exactly what behavior moved.”

## 2:40–3:05 — Export

Download Python or JavaScript.

“Once the policy is verified, it can leave RuleForge as standalone code.”

## 3:05–3:30 — Technical close

“The backend is FastAPI with SQLAlchemy. The core contains a deterministic interpreter, constraint-based analyzer, dependency graph cycle detector, bounded test generator, regression runner, and code exporters. The interface is responsive and keyboard accessible, and the repository includes automated tests, Docker deployment, CI, and full documentation.”
