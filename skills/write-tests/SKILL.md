---
name: write-tests
description: Use when writing or extending Python unit and integration tests for backend services, FastAPI endpoints, SQLAlchemy services, or Python libraries.
compatibility: Requires Python 3.11+, pytest, pytest-asyncio, polyfactory
allowed-tools: Bash Read Write
---

# Write Tests

Use this skill to write readable, independent tests that verify behavior rather than implementation details.

## Quick Start

1. Inspect existing tests for local naming, fixtures, clients, factories, and markers.
2. If the test location or markers are unclear, use `test-architecture`.
3. If fixtures, containers, factories, cleanup, or xdist behavior are missing, use `test-fixtures-infra`.
4. Use `scripts/create_test_module.py` when creating a new `act.py`, `error.py`, or named scenario file.
5. Read [Test Patterns](references/PATTERNS.md) for Arrange -> Act -> Assert examples and assertion rules.
6. Write the smallest test set that covers the requested behavior.

## Rules

- Test behavior visible to the caller, not private implementation details.
- Keep one independent business scenario per test.
- Separate unit and integration tests.
- Structure every test as Arrange -> Act -> Assert.
- Every Python test must have `@pytest.mark.unit` or `@pytest.mark.integration`.
- Every Python test must have a business entity/process marker such as `annotation`, `floor`, `auth`, or `shared`.
- Unit tests must not start external infrastructure.
- Integration tests may use real dependencies, but the test body must not branch on Docker Compose, testcontainers, CI, hostnames, or ports.
- Use `polyfactory` factories instead of large hand-built objects when most fields are irrelevant.
- Assert concrete behavior: status codes, response models, object fields, emitted errors, and persisted state.

## Inputs To Gather

- Unit or integration test.
- Business entity/process marker.
- Endpoint, service, or use case under test.
- Auth role or permission context.
- Existing fixtures and factories to reuse.
- Expected success, error, and edge-case behavior.

## Related Skills

- `test-architecture`: test directory structure, placement, markers, and review checklist.
- `test-fixtures-infra`: pytest fixtures, factories, testcontainers, cleanup, and xdist isolation.
- `test-ci-setup`: router for CI test setup; delegates to `test-ci-setup-gitlab` or `test-ci-setup-github` based on the repo's CI provider.

## Scripts

```bash
python scripts/create_test_module.py \
  --root . \
  --kind integration \
  --entity annotation \
  --action get \
  --case act \
  --marker annotation
```

Use `--case error` for error-path files and descriptive names such as `--case with_pagination` for complex scenario files.
