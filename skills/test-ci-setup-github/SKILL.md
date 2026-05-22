---
name: test-ci-setup-github
description: Use when configuring GitHub Actions test workflows, service containers, Docker Compose test infrastructure, coverage reports, junit reports, or task-based test workflows on GitHub.
compatibility: Works with GitHub Actions, Taskfile, Docker Compose, pytest, pytest-cov, uv
allowed-tools: Bash Read Write
---

# Test CI Setup — GitHub

Use this skill to make local and GitHub Actions test execution consistent and report-friendly.

## Quick Start

1. Read [CI Reference](references/CI.md).
2. Put repeatable test commands behind `task`.
3. Use Docker Compose for local prestarted dependencies when that matches the project workflow.
4. Use GitHub Actions `services:` for CI integration tests, with the job running inside a `container:` so service aliases resolve as DNS names.
5. Publish `coverage.xml` and `junit.xml` as workflow artifacts.

## Decisions This Skill Owns

- Local `task` commands for unit and integration tests.
- Docker Compose infrastructure startup tasks.
- Test database initialization tasks.
- GitHub Actions `services:` for PostgreSQL, Redis, MinIO, Vault, and similar dependencies.
- Whether the test job runs in a `container:` (alias-based DNS) or on a standard runner (`localhost:<host-port>` via `ports:`).
- Coverage and junit artifact paths.
- Coverage thresholds via `--cov-fail-under`.
- Concurrency / cancel-in-progress as the GitHub equivalent of GitLab's `interruptible`.

## Rules

- CI integration tests should use GitHub `services:` rather than starting testcontainers inside the job.
- If the job needs the same hostnames as the local `task` command (e.g. `test-db`, `test-redis`), run the job inside a `container:` so service keys resolve as DNS names. Otherwise expose `ports:` and use `localhost:<host-port>`.
- Keep service hostnames and ports in environment variables or fixtures.
- Test bodies must not contain CI-specific branching.
- CI jobs must preserve `reports/coverage.xml` and `reports/junit.xml` via `actions/upload-artifact`.
- Enforce coverage threshold with `--cov-fail-under=<minimum_percent>` — GitHub has no `coverage:` regex equivalent.
- Prefer one task command that works locally and in CI with different environment values.
