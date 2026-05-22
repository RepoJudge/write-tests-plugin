# Architecture Reference

## Test placement

For TypeScript components and functions, tests may live next to the component:

```text
src/components/Button/Button.tsx
src/components/Button/Button.test.ts
```

For backend services and Python libraries, tests live in a separate `tests/` directory:

```text
project/
├── src/
└── tests/

library/
├── module_name/
└── tests/
```

The layout must make unit tests, integration tests, fixtures, factories, and container infrastructure easy to find.

## Full Directory Layout

```
tests/
├── conftest.py                          # Root: pytest_plugins + warnings suppression
├── fixtures/
│   ├── __init__.py                      # pytest_plugins = ["tests.fixtures.entities", "tests.fixtures.containers"]
│   ├── entities/
│   │   ├── __init__.py                  # pytest_plugins = ["tests.fixtures.entities.branch", ...]
│   │   ├── branch.py                    # BranchFactory + branch_factory fixture
│   │   ├── floor.py
│   │   └── annotation.py
│   └── containers/
│       ├── __init__.py                  # pytest_plugins = ["tests.fixtures.containers.postgres", ...]
│       ├── postgres/
│       │   ├── __init__.py              # pytest_plugins = ["tests.fixtures.containers.postgres.container",
│       │   │                            #                   "tests.fixtures.containers.postgres.cleanup"]
│       │   ├── container.py             # postgres_container, db_engine, uow fixtures
│       │   └── cleanup.py               # db_cleanup fixture (truncate all tables)
│       └── redis/
│           ├── __init__.py
│           ├── container.py             # redis_container, redis_client fixtures
│           └── cleanup.py               # redis_cleanup fixture (FLUSHDB)
├── integration/
│   ├── annotation/
│   │   ├── get/
│   │   │   ├── act.py                   # happy-path integration tests
│   │   │   └── error.py                 # error/edge case integration tests
│   │   └── create/
│   │       ├── act.py
│   │       └── error.py
│   └── floor/
│       └── ...
└── unit/
    ├── annotation/
    │   └── get/
    │       ├── act.py
    │       └── error.py
    └── services/
        └── annotation_service/
            ├── act.py
            └── error.py
```

Use `act.py` for happy paths and main business scenarios. Use `error.py` for errors, edge cases, missing permissions, and invalid input.

For complex scenarios, create a descriptive file next to them:

```text
with_pagination.py
with_deleted_entities.py
with_permissions.py
```

## __init__.py plugin chain

The chain allows pytest to auto-discover fixtures without explicit imports.

### tests/conftest.py
```python
pytest_plugins = ["tests.fixtures"]
```

### tests/fixtures/__init__.py
```python
pytest_plugins = [
    "tests.fixtures.entities",
    "tests.fixtures.containers",
]
```

### tests/fixtures/containers/__init__.py
```python
pytest_plugins = [
    "tests.fixtures.containers.postgres",
    # "tests.fixtures.containers.redis",  # uncomment if needed
]
```

### tests/fixtures/containers/postgres/__init__.py
```python
pytest_plugins = [
    "tests.fixtures.containers.postgres.container",
    "tests.fixtures.containers.postgres.cleanup",
]
```

### tests/fixtures/entities/__init__.py
```python
pytest_plugins = [
    "tests.fixtures.entities.branch",
    "tests.fixtures.entities.floor",
    "tests.fixtures.entities.annotation",
]
```

## Naming conventions

| Concept | Convention | Example |
|---|---|---|
| Container fixture | `{db}_container` | `postgres_container` |
| Engine fixture | `db_engine` | `db_engine` |
| Session/UoW fixture | `uow` | `uow` |
| Cleanup fixture | `{db}_cleanup` | `db_cleanup` |
| Factory class | `{Model}Factory` | `AnnotationFactory` |
| Factory fixture | `{model}_factory` | `annotation_factory` |
| Client tuple fixture | `clients_v{n}` | `clients_v1` |
| Client fixture | `client_{role}_v{n}` | `client_user_v1` |

## Marker strategy

Every test must have:
1. `@pytest.mark.integration` OR `@pytest.mark.unit`
2. A business entity/process marker, e.g. `@pytest.mark.annotation`, `@pytest.mark.floor`, `@pytest.mark.auth`
3. `@pytest.mark.asyncio` (can be omitted when `asyncio_mode = "auto"`)

```python
@pytest.mark.integration
@pytest.mark.annotation
async def test_something(): ...
```

Marker examples:

```bash
pytest -m unit
pytest -m integration
pytest -m "integration and annotation"
```

Register all markers in `pyproject.toml` or `pytest.ini` and use `--strict-markers` so missing marker declarations fail early.

## Code review checklist

- Test is in the expected location.
- Test has `unit` or `integration` marker.
- Test has a business entity/process marker.
- Test reads as Arrange -> Act -> Assert.
- Unit test does not use external infrastructure.
- Integration test is isolated by data.
- Test does not depend on run order.
- Test does not depend on mocks from another test.
- Test is compatible with `pytest-xdist`.
- PostgreSQL and Redis are isolated per worker when tests run in parallel.
- External state is cleaned before integration tests through fixtures.
- CI publishes `junit.xml` and `coverage.xml`.
- CI integration tests use GitLab services.
