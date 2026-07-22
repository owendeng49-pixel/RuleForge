# Scalability Plan

## Current scale

The included deployment supports a small team or hackathon audience with one API process and SQLite. Core operations are bounded and deterministic.

## Horizontal API scaling

The FastAPI layer is stateless once project data is stored in a shared PostgreSQL database. Multiple instances can run behind a load balancer.

## Worker extraction

Analysis and test generation are pure module calls. For very large projects they can be submitted to a queue:

```text
API → Redis/SQS queue → worker pool → result table/object storage
```

Workers can scale independently from web traffic.

## Database growth

Move from SQLite to PostgreSQL by setting `DATABASE_URL`. Future normalized tables could include:

- organizations and memberships;
- projects and versions;
- input definitions;
- rules and actions;
- test suites and results;
- immutable audit events.

Indexes should cover project ownership, update time, and version lookups.

## Rule execution performance

For a project with `R` rules and `C` total condition leaves, one evaluation is approximately `O(R log R + C)` because rules are sorted and then evaluated once.

Optimizations for larger projects:

- cache sorted rules by project version;
- precompile condition trees into immutable internal objects;
- index rules by fields and event type;
- skip rules whose required fields are absent;
- batch scenarios in worker processes;
- store static-analysis results by project version.

## Test generation controls

Naive Cartesian combinations grow exponentially. RuleForge avoids that by:

- capping candidate values per input;
- generating one-field boundary cases;
- selecting a limited set of important fields;
- using pairwise combinations;
- enforcing an API suite limit of 200.

## Reliability

- health endpoint for orchestration;
- database pool pre-ping;
- optimistic concurrency;
- deterministic fixed project versions;
- CI test gate;
- repeatable container deployment.
