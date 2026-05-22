# Test Patterns

This reference is for writing test bodies. For directory structure and marker registration, use `test-architecture`. For fixtures, factories, containers, cleanup, or xdist isolation, use `test-fixtures-infra`. For CI, Docker Compose, and task commands, use `test-ci-setup` (routes to GitLab or GitHub).

## Arrange -> Act -> Assert

Each test should read as:

1. Arrange: prepare data, environment, and mocks.
2. Act: execute the behavior under test.
3. Assert: verify concrete behavior.

Keep these sections visually separated. Do not hide important setup in another test or rely on data created elsewhere.

## Integration Test Template

Every integration test follows **Arrange -> Act -> Assert** and covers one independent business scenario.

```python
# tests/integration/<entity>/<action>/act.py
from __future__ import annotations

from uuid import uuid4

import pytest
from httpx import codes

from src.models import Annotation, Branch, Floor, Link
from src.schemas.v1 import AnnotationBatchResponseV1
from src.uow import UnitOfWork
from tests.fixtures.entities.annotation import AnnotationFactory
from tests.fixtures.entities.branch import BranchFactory
from tests.fixtures.entities.floor import FloorFactory

EXPECTED_ANNOTATION_COUNT = 2


@pytest.mark.integration
@pytest.mark.annotation
async def test_get_annotations_without_object_types_returns_all_annotations(
    clients_v1: ClientTuple,
    uow: UnitOfWork,
    branch_factory: type[BranchFactory],
    floor_factory: type[FloorFactory],
    annotation_factory: type[AnnotationFactory],
) -> None:
    # Arrange
    branch = branch_factory.build()
    floor = floor_factory.build(branch_id=branch.id)
    annotations = annotation_factory.batch(EXPECTED_ANNOTATION_COUNT, floor_id=floor.id)
    cell = Link(object_guid=uuid4(), annotation_id=annotations[0].id)

    async with uow as uow_:
        await uow_.get_repository(Branch).create(branch)
        await uow_.get_repository(Floor).create(floor)
        await uow_.get_repository(Annotation).create_many(annotations)
        await uow_.get_repository(Link).create(cell)

    # Act
    response = await clients_v1.user.get(f"/floor/{floor.id}/annotations")

    # Assert
    assert response.status_code == codes.OK
    batch = AnnotationBatchResponseV1.model_validate(response.json())
    assert len(batch.annotations) == EXPECTED_ANNOTATION_COUNT

    for item in batch.annotations:
        if item.id == annotations[0].id:
            assert item.cell_guid == cell.object_guid
        else:
            assert item.cell_guid is None
```

## Error Test Template

```python
# tests/integration/<entity>/<action>/error.py

@pytest.mark.integration
@pytest.mark.annotation
async def test_get_annotations_floor_not_found(
    clients_v1: ClientTuple,
) -> None:
    # Arrange
    floor_id = uuid4()

    # Act
    response = await clients_v1.user.get(f"/floor/{floor_id}/annotations")

    # Assert
    assert response.status_code == codes.NOT_FOUND


@pytest.mark.integration
@pytest.mark.annotation
async def test_get_annotations_unauthorized(
    clients_v1: ClientTuple,
) -> None:
    # Arrange
    floor_id = uuid4()

    # Act
    response = await clients_v1.anonymous.get(f"/floor/{floor_id}/annotations")

    # Assert
    assert response.status_code == codes.UNAUTHORIZED
```

## Unit Test Template

```python
# tests/unit/<entity>/<action>/act.py

@pytest.mark.unit
@pytest.mark.annotation
async def test_annotation_service_returns_list(
    annotation_factory: type[AnnotationFactory],
) -> None:
    # Arrange
    annotations = annotation_factory.batch(3)
    service = AnnotationService(repo=MockAnnotationRepo(annotations))

    # Act
    result = await service.get_by_floor(floor_id=uuid4())

    # Assert
    assert len(result) == 3
```

Unit tests must not start external infrastructure. Mock databases, HTTP services, Redis, S3, Kafka, and filesystem interactions unless that dependency is the subject of the test.

## Complex Scenario Template

For files with complex multi-step scenarios create a named file:

```python
# tests/integration/annotation/get/with_pagination.py

@pytest.mark.integration
@pytest.mark.annotation
async def test_get_annotations_pagination(
    clients_v1: ClientTuple,
    uow: UnitOfWork,
    floor_factory: type[FloorFactory],
    annotation_factory: type[AnnotationFactory],
    branch_factory: type[BranchFactory],
) -> None:
    ...
```

## Common Assertion Helpers

```python
def assert_response_matches_model(
    response_item: dict,
    model_instance: Any,
    fields: list[str],
) -> None:
    """Assert that response JSON matches model fields."""
    for field in fields:
        assert str(response_item[field]) == str(getattr(model_instance, field)), (
            f"Field {field!r} mismatch: "
            f"{response_item[field]!r} != {getattr(model_instance, field)!r}"
        )
```

## Assertions

Avoid implicit assertions:

```python
assert response
assert response.json()
```

Assert concrete behavior:

```python
assert response.status_code == codes.OK
payload = AnnotationBatchResponseV1.model_validate(response.json())
assert len(payload.annotations) == 3
```

## Running focused tests

```bash
# Unit only (no containers, fast)
pytest -m unit

# Integration only (uses fixture-configured services)
pytest -m integration

# Specific domain
pytest -m "integration and annotation"

# One test
pytest tests/integration/annotation/get/act.py::test_get_annotations_without_object_types_returns_all_annotations
```

If a test fails only under random order, it depends on shared state, test order, or mocks from another test. Fix the test isolation instead of pinning the order.

## Anti-patterns

- Tests without `unit` or `integration` marker.
- Tests without a business entity/process marker.
- Mixing unit and integration approaches in one test.
- Starting external dependencies from unit tests.
- Depending on data, mocks, or side effects from another test.
- Combining independent business scenarios in one test.
- Manual database or Redis cleanup inside test functions.
- Branching inside test functions based on Docker Compose, testcontainers, or CI hostnames.
- Implicit checks such as `assert response` or `assert response.json()`.

## Code review checklist

- Test is in the expected location.
- Test has `unit` or `integration` marker.
- Test has a business entity/process marker.
- Test reads as Arrange -> Act -> Assert.
- Unit test does not use external infrastructure.
- Integration test is isolated by data.
- Test does not depend on run order.
- Test does not depend on mocks from another test.
