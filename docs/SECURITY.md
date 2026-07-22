# Security

## Threat model

RuleForge stores user-authored logic and executes it as data. The central security requirement is preventing rule content from becoming executable server code.

## Controls

- The evaluator implements an allowlisted set of operators and actions.
- No use of Python `eval`, `exec`, template evaluation, or shell execution occurs during rule evaluation.
- User content is rendered through HTML escaping in the frontend.
- SQLAlchemy parameterizes database operations.
- JSON bodies are validated by Pydantic.
- Mutation requests require `X-RuleForge-Request: 1`.
- The application does not use cookie authentication in this version.
- A Content Security Policy blocks inline scripts and third-party content. Inline styles are allowed for dynamic progress and health indicators.
- `X-Frame-Options: DENY` prevents clickjacking.
- `X-Content-Type-Options: nosniff` prevents MIME sniffing.
- Permissions Policy disables camera, microphone, and geolocation.
- Project versions reject stale writes.
- Exported source is returned as text and never run by the server.

## Production additions

A public multi-user deployment should add:

- authentication and project authorization;
- per-user and per-IP rate limits;
- request-size limits at the proxy;
- PostgreSQL backups;
- audit logging;
- encrypted secrets management;
- dependency scanning and image scanning;
- TLS termination;
- structured security monitoring.
