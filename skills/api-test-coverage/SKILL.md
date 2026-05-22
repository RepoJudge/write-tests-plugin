---
name: api-test-coverage
description: Use when planning, reviewing, or writing REST API test cases to ensure complete coverage. Triggers when the user asks what to test for an endpoint, wants a test coverage checklist, needs to verify they haven't missed edge cases, or is writing tests for POST/PUT/GET/DELETE HTTP endpoints, or wants to check authorization and error status code handling. Always use this skill before writing API tests to define the full scenario list.
---

# API Test Coverage

Use this skill to define what to test for an HTTP or MPC endpoint before writing any test code. The goal is to derive a scenario list that covers the happy path, edge cases, and errors — without over-testing.

## Process

1. Identify the endpoint type: POST, PUT, GET, DELETE, or MPC.
2. Inspect the DTO and API documentation to understand required vs. optional fields.
3. Work through the relevant checklist below and mark which scenarios apply.
4. Produce a numbered scenario list, then hand off to `write-tests` to implement.

## DTO Completeness

Before writing any test, verify the response model covers what the UI needs:

- Compare the DTO fields against the frontend mockup or design spec.
- Every field the UI renders must be present in the response.
- Fields the backend computes but the frontend never uses are candidates for removal.

Validation rules (format, range, required) may live on the frontend by team agreement — confirm this before adding backend validation tests.

## Timeouts

Include a timeout check when the endpoint may handle large payloads or run slow queries:

- The default timeout must not starve large-but-valid requests.
- The timeout must still fire for requests that are genuinely stuck.

## POST / create endpoint checklist

| # | Scenario |
|---|----------|
| 1 | All fields provided with valid values — success response |
| 2 | Only required fields provided — success response |
| 3 | One required field missing — error response with field name |
| 4 | All fields missing (empty body) — error response |
| 5 | GET-style: empty list returned when no matching data exists |
| 6 | GET-style: populated list returned after data is added |
| 7 | Filtered request (date range, status, etc.) — only matching items returned |
| 8 | Invalid value for a typed parameter — error status + description in body |
| 9 | Valid ID in path/body — correct object returned |
| 10 | Non-existent ID in valid format — not-found error |
| 11 | Malformed ID (wrong format/type) — validation error |
| 12 | Authorization: valid token — request succeeds |
| 13 | Authorization: missing or expired token — rejected |

## PUT / update endpoint checklist

| # | Scenario |
|---|----------|
| 1 | Full update with all valid fields — success |
| 2 | Partial update (subset of fields in body) — only provided fields change |
| 3 | Update by non-existent ID — not-found error |
| 4 | Update by malformed ID — validation error |
| 5 | Invalid value for a field — error response with field name |
| 6 | All fields invalid simultaneously — error lists all violations |
| 7 | Authorization: valid token — request succeeds |
| 8 | Authorization: missing or expired token — rejected |

## DELETE endpoint checklist

| # | Scenario |
|---|----------|
| 1 | Delete by valid, existing ID — success, resource gone |
| 2 | Delete by non-existent ID — not-found error |
| 3 | Delete by malformed ID — validation error |
| 4 | Authorization: valid token — request succeeds |
| 5 | Authorization: missing or expired token — rejected |

## GET / list endpoint checklist

| # | Scenario |
|---|----------|
| 1 | No query parameters — returns all accessible items |
| 2 | Filter applied — only matching items returned |
| 3 | Filter that matches nothing — empty list (not an error) |
| 4 | Pagination parameters — correct page size and offset |
| 5 | Invalid filter value — error response |
| 6 | Authorization: valid token — request succeeds |
| 7 | Authorization: missing or expired token — rejected |

## Status codes and response bodies

Always assert both the status code and the response body shape — a correct status with a wrong body is still a bug.

**Success (2xx)**
- Body contains the created/updated resource, or is empty for operations that return nothing.
- Assert every field the caller depends on, not just that the status is 200.

**Client error (4xx)**
- Body must contain a machine-readable error identifier and a human-readable description.
- Assert the specific code (400, 401, 403, 404, 409, 422, …) — do not accept any 4xx as passing.

**Server error (5xx)**
- Triggered by unavailable dependencies or unexpected exceptions.
- Body may contain a correlation ID for log lookup; must not expose internal stack traces.
- Add a scenario for each downstream dependency that can become unavailable.

**Domain-specific codes (e.g. 406, 409, 422)**
- Add one scenario per distinct business rule that triggers a non-generic code.
- Assert the exact code and the error description in the body.

## Authorization

Endpoints that require authentication must be tested with:

- A valid token — expect success.
- No token — expect rejection.
- An expired or revoked token — expect rejection (if your auth system supports revocation).

Do not share tokens between tests. Generate a fresh token per test or use a fixture scoped to the test.

## Output format

Produce a numbered scenario list before writing any code:

```
Scenarios for POST /api/v1/items:
1. All valid fields → 201, item in response
2. Required fields only → 201, optional fields null
3. Missing `name` → 400, error.field = "name"
4. Empty body → 400
5. Valid ID filter → 200, only matching items
6. Non-existent ID → 404
7. Malformed UUID → 400
8. No auth token → 401
```

Get the user to confirm the list, then use `write-tests` to implement.

## Related skills

- `write-tests`: implements the scenarios as pytest test functions.
- `test-architecture`: decides file placement and pytest markers.
- `test-fixtures-infra`: provides factories, containers, and cleanup.
