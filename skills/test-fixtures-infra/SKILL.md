---
name: test-fixtures-infra
description: Use when creating or fixing pytest fixtures, polyfactory factories, testcontainers, database or Redis cleanup, external dependency setup, or pytest-xdist isolation.
compatibility: Requires pytest, pytest-asyncio, polyfactory, pytest-xdist, testcontainers, Docker for integration tests
allowed-tools: Bash Read Write
---

# Test Fixtures And Infrastructure

Use this skill when tests need reusable data builders, clients, containers, external services, cleanup, or parallel-run safety.

## Quick Start

1. Read [Fixture Patterns](references/FIXTURES.md).
2. Reuse the project's existing fixture plugin chain before adding new patterns.
3. Use `scripts/create_entity_factory.py` for new entity factory files.
4. Put infrastructure selection in fixtures and environment variables, not in tests.
5. Use `polyfactory` for entity factories.
6. Make integration fixtures safe under `pytest-xdist`.

## Decisions This Skill Owns

- `tests/fixtures/**` plugin chain.
- Entity factories and factory templates.
- HTTP client fixtures.
- PostgreSQL, Redis, MinIO, Kafka, Vault, Consul, or other integration dependencies.
- testcontainers vs prestarted Docker Compose services vs GitLab services.
- Database and Redis cleanup fixtures.
- Worker isolation for `pytest -n auto --dist=loadgroup`.

## Rules

- Unit tests must not depend on containers or external services.
- Integration tests can use real dependencies, but test functions must not know how they were started.
- Prefer env DSNs such as `DB_DSN`, `DB__URI`, and `REDIS_DSN` when infrastructure is already running.
- Fall back to testcontainers for self-contained local integration runs.
- Clean external state in fixtures, not in test functions.
- Isolate PostgreSQL and Redis per xdist worker using per-worker containers, schemas, databases, Redis DBs, or key prefixes.

## Assets

- [Factory template](assets/factory_template.md) for `polyfactory` entity fixtures.

## Scripts

```bash
python scripts/create_entity_factory.py \
  --root . \
  --model Annotation \
  --import-from src.models
```

Use `--factory-kind sqlalchemy` or `--factory-kind dataclass` when the model type requires a different `polyfactory` base.
