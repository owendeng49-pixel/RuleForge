# Validation Report

Validation was performed in the provided build environment on July 21, 2026.

## Automated results

- **33 automated tests passed**
- **85% application-source coverage** with branch coverage enabled
- Python application source compiled successfully
- Frontend JavaScript passed `node --check`
- Generated Python export compiled and executed in tests
- API CRUD, version conflicts, analysis, simulation, test generation, test running, exports, health, and security headers were exercised
- Accessibility/UI contract checks passed

## Performance smoke benchmark

Using the built-in shipping policy and 2,000 deterministic evaluations:

- median: approximately **0.068 ms**
- p95: approximately **0.096 ms**
- maximum observed: approximately **0.398 ms**

These figures describe this build environment only and are not a production capacity guarantee.

## HTTP smoke test

The FastAPI server was started locally and the following were checked:

- `/health` returned an OK service response
- security response headers were present
- the application JavaScript asset was served
- the homepage is covered by API integration tests

## Not tested in this environment

- Docker image build, because the Docker executable is unavailable
- third-party cloud deployment, because no deployment account is connected
- browser-specific visual regression screenshots

The repository includes repeatable Docker, Compose, and Render configuration for those next steps.
