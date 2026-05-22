# Fixture Patterns

## Containers

Keep infrastructure selection inside fixtures and environment variables. Test functions should look the same whether dependencies come from:

1. Docker Compose started by the developer.
2. testcontainers started by pytest.
3. GitLab CI `services`.

Prefer environment DSNs such as `DB_DSN` and `REDIS_DSN` when they are present; otherwise fall back to testcontainers for local integration runs.

### PostgreSQL — container.py

```python
# tests/fixtures/containers/postgres/container.py
from __future__ import annotations

import os
from collections.abc import AsyncGenerator, Generator
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from testcontainers.postgres import PostgresContainer

from src.database import Base  # your declarative base
from src.uow import UnitOfWork


def _pg_url(container: PostgresContainer | None, driver: str = "asyncpg") -> str:
    if dsn := os.getenv("DB_DSN"):
        return dsn
    if container is None:
        raise RuntimeError("DB_DSN is required when postgres container is disabled")
    host = container.get_container_host_ip()
    port = container.get_exposed_port(5432)
    user = container.username
    password = container.password
    db = container.dbname
    return f"postgresql+{driver}://{user}:{password}@{host}:{port}/{db}"


@pytest.fixture(scope="session")
def postgres_container() -> Generator[PostgresContainer | None, Any, None]:
    if os.getenv("DB_DSN"):
        yield None
        return

    with PostgresContainer(image="postgres:16-alpine") as container:
        yield container


@pytest.fixture(scope="session")
async def db_engine(
    postgres_container: PostgresContainer | None,
) -> AsyncGenerator[AsyncEngine, None]:
    engine = create_async_engine(_pg_url(postgres_container), echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture(scope="function")
async def uow(
    db_engine: AsyncEngine,
    db_cleanup: None,  # ensure cleanup runs before each DB test
) -> AsyncGenerator[UnitOfWork, None]:
    async with UnitOfWork(db_engine) as uow:
        yield uow
```

### PostgreSQL — cleanup.py

```python
# tests/fixtures/containers/postgres/cleanup.py
from __future__ import annotations

import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine


@pytest_asyncio.fixture(scope="function")
async def db_cleanup(db_engine: AsyncEngine) -> None:
    """Truncate all tables before each test for isolation."""
    async with db_engine.begin() as conn:
        # Get all table names excluding alembic
        result = await conn.execute(
            text(
                "SELECT tablename FROM pg_tables "
                "WHERE schemaname = 'public' "
                "AND tablename != 'alembic_version'"
            )
        )
        tables = [row[0] for row in result]
        if tables:
            await conn.execute(
                text(f"TRUNCATE {', '.join(tables)} RESTART IDENTITY CASCADE")
            )
```

Use `db_cleanup` as a dependency of DB-facing fixtures such as `uow`, `db_session`, or API clients that can mutate database state. Do not put cleanup SQL inside test functions.

### Redis — container.py

```python
# tests/fixtures/containers/redis/container.py
from __future__ import annotations

import os
from collections.abc import AsyncGenerator, Generator
from typing import Any

import pytest
import pytest_asyncio
from testcontainers.redis import RedisContainer


def _redis_url(container: RedisContainer | None) -> str:
    if dsn := os.getenv("REDIS_DSN"):
        return dsn
    if container is None:
        raise RuntimeError("REDIS_DSN is required when redis container is disabled")
    host = container.get_container_host_ip()
    port = container.get_exposed_port(6379)
    return f"redis://{host}:{port}"


@pytest.fixture(scope="session")
def redis_container() -> Generator[RedisContainer | None, Any, None]:
    if os.getenv("REDIS_DSN"):
        yield None
        return

    with RedisContainer(image="redis:7.2-alpine") as container:
        yield container


@pytest_asyncio.fixture(scope="session")
async def redis_client(
    redis_container: RedisContainer | None,
) -> AsyncGenerator:
    from redis import asyncio as aioredis  # noqa: PLC0415

    redis = aioredis.from_url(_redis_url(redis_container))
    yield redis
    await redis.aclose()
```

### Redis — cleanup.py

```python
# tests/fixtures/containers/redis/cleanup.py
import pytest_asyncio
from redis.asyncio import Redis


@pytest_asyncio.fixture(scope="function")
async def redis_cleanup(redis_client: Redis) -> None:
    """Flush all Redis data before each test."""
    await redis_client.flushdb()
```

Use `redis_cleanup` as a dependency of Redis-facing fixtures or tests. Do not call `FLUSHDB` from each test.

## Parallel execution

Integration tests must work with:

```bash
pytest -n auto --dist=loadgroup
```

`pytest-xdist` runs each worker as a separate pytest process. Session-scoped fixtures are created per worker, so the simplest testcontainers pattern is to let each worker own its container and all resources derived from it.

### PostgreSQL testcontainers pattern

This pattern is adapted from `replan`: do not start containers for unit-only runs; for integration runs, create a PostgreSQL container per xdist worker, initialize schema once per worker, and clean tables around each DB test.

```python
def _has_integration_marker(request: pytest.FixtureRequest) -> bool:
    return any(
        item.get_closest_marker("integration") is not None
        for item in request.session.items
    )


@pytest.fixture(scope="session")
def postgres_container(
    request: pytest.FixtureRequest,
) -> Generator[PostgresContainer, Any]:
    if not _has_integration_marker(request):
        yield None
        return

    container = PostgresContainer(image="postgres:16-alpine", driver="asyncpg")
    container.start()
    try:
        yield container
    finally:
        container.stop()
```

Initialize database objects once per worker. Use `NullPool` so async connections are not shared across event loops or worker processes:

```python
@pytest.fixture(scope="session")
async def setup_database(
    postgres_container: PostgresContainer,
    load_integration_env: None,
) -> None:
    engine = create_async_engine(os.environ["DB__URI"], poolclass=NullPool)
    async with engine.begin() as conn:
        await conn.execute(text("CREATE SCHEMA IF NOT EXISTS raw"))
        await conn.run_sync(BaseModel.metadata.create_all)
    await engine.dispose()
```

Clean state in a fixture, not in test bodies:

```python
@pytest.fixture
async def _cleanup_database(uow: UnitOfWork) -> AsyncGenerator[None]:
    yield
    async with uow as uow_:
        tables_to_clean = [
            f'"{table.schema}"."{table.name}"' if table.schema else table.name
            for table in BaseModel.metadata.sorted_tables
        ]
        if tables_to_clean:
            await uow_.session.execute(
                text(
                    "TRUNCATE TABLE "
                    f"{', '.join(tables_to_clean)} "
                    "RESTART IDENTITY CASCADE"
                )
            )
```

Tests that need database cleanup can opt in with a small autouse fixture in that module:

```python
@pytest.fixture(autouse=True)
async def cleanup_db(_cleanup_database: None) -> None:
    return None
```

### Shared service pattern

When workers share one external PostgreSQL service, isolate by database or schema:

```text
gw0 -> test_db_gw0
gw1 -> test_db_gw1
gw2 -> test_db_gw2
```

```python
@pytest.fixture(scope="session")
def db_schema(worker_id: str) -> str:
    return f"test_{worker_id}"
```

### Redis xdist pattern

The `replan` Redis fixture maps each xdist worker to a Redis DB. This also works when CI provides one shared Redis service:

```text
gw0 -> redis://test-redis:6379/0
gw1 -> redis://test-redis:6379/1
gw2 -> redis://test-redis:6379/2
```

Redis DB implementation:

```python
_REDIS_MAX_DBS = 16


def _worker_db_number() -> int:
    worker = os.environ.get("PYTEST_XDIST_WORKER", "master")
    if worker == "master":
        return 0
    try:
        num = int(worker.lstrip("gw"))
        return (num % (_REDIS_MAX_DBS - 1)) + 1
    except ValueError:
        return 0


def _redis_url(container: RedisContainer, db: int = 0) -> str:
    host = container.get_container_host_ip()
    port = container.get_exposed_port(container.port)
    return f"redis://{host}:{port}/{db}"


@pytest.fixture(scope="session")
async def redis_client(redis_container: RedisContainer) -> AsyncGenerator:
    redis = aioredis.from_url(_redis_url(redis_container, db=_worker_db_number()))
    yield redis
    await redis.close()
```

If the service has fewer DBs than workers, use key prefixes instead:

```python
@pytest.fixture(scope="session")
def redis_key_prefix(worker_id: str) -> str:
    return f"test:{worker_id}:"
```

The cleanup fixture must clean only the current worker's database/schema, Redis DB, or key prefix.

---

## Entity Factories

Use `polyfactory` to build model instances without hitting the database.
Do not create large objects manually inside a test unless those fields are relevant to the scenario.

### Pattern — fixtures/entities/annotation.py

```python
# tests/fixtures/entities/annotation.py
from __future__ import annotations

import pytest
from polyfactory.factories.pydantic_factory import ModelFactory
# OR for SQLAlchemy models:
# from polyfactory.factories.sqlalchemy_factory import SQLAlchemyFactory

from src.models import Annotation


class AnnotationFactory(ModelFactory[Annotation]):
    __model__ = Annotation
    # Override specific fields if needed:
    # name = "test-annotation"
    # is_active = True


@pytest.fixture
def annotation_factory() -> type[AnnotationFactory]:
    return AnnotationFactory
```

### SQLAlchemy model factory (async persistence)

```python
from polyfactory.factories.sqlalchemy_factory import SQLAlchemyFactory
from sqlalchemy.ext.asyncio import AsyncSession


class AnnotationFactory(SQLAlchemyFactory[Annotation]):
    __model__ = Annotation
    __async_session__ = None  # injected via fixture

    @classmethod
    def set_session(cls, session: AsyncSession) -> None:
        cls.__async_session__ = session


@pytest.fixture
def annotation_factory(db_session: AsyncSession) -> type[AnnotationFactory]:
    AnnotationFactory.set_session(db_session)
    return AnnotationFactory
```

### Building vs creating

```python
# build() — creates instance in memory, no DB
annotation = annotation_factory.build()
annotation = annotation_factory.build(floor_id=floor.id)

# batch(n) — creates n instances in memory
annotations = annotation_factory.batch(3, floor_id=floor.id)

# create() — persists to DB (requires AsyncSession)
annotation = await annotation_factory.create_async()
```

---

## HTTP Client Fixtures

```python
# tests/fixtures/entities/clients.py
from __future__ import annotations

from collections.abc import AsyncGenerator
from dataclasses import dataclass

import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from src.main import app  # your FastAPI app
from src.auth import create_access_token  # your JWT helper


@dataclass
class ClientTuple:
    user: AsyncClient
    manager: AsyncClient
    anonymous: AsyncClient

    def __iter__(self):
        return iter((self.user, self.manager, self.anonymous))


def _make_auth_headers(role: str) -> dict[str, str]:
    token = create_access_token(subject="test-user", role=role)
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture(scope="function")
async def clients_v1(
    db_cleanup: None,  # ensure API tests start with clean database state
) -> AsyncGenerator[ClientTuple, None]:
    transport = ASGITransport(app=app)
    base = "http://test/api/v1"

    async with (
        AsyncClient(transport=transport, base_url=base, headers=_make_auth_headers("user")) as user,
        AsyncClient(transport=transport, base_url=base, headers=_make_auth_headers("manager")) as manager,
        AsyncClient(transport=transport, base_url=base) as anonymous,
    ):
        yield ClientTuple(user=user, manager=manager, anonymous=anonymous)
```
