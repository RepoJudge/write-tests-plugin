---
name: test-ci-setup-gitlab
description: Use when configuring GitLab CI test jobs, services, Docker Compose test infrastructure, coverage reports, junit reports, or task-based test workflows on GitLab.
compatibility: Works with GitLab CI, Taskfile, Docker Compose, pytest, pytest-cov
allowed-tools: Bash Read Write
---

# Test CI Setup — GitLab

Use this skill to make local and GitLab CI test execution consistent and report-friendly.

## Quick Start

1. Read [CI Reference](references/CI.md).
2. Put repeatable test commands behind `task`.
3. Use Docker Compose for local prestarted dependencies when that matches the project workflow.
4. Use GitLab `services` for CI integration tests.
5. Publish `coverage.xml` and `junit.xml` or project-specific equivalents.

## Decisions This Skill Owns

- Local `task` commands for unit and integration tests.
- Docker Compose infrastructure startup tasks.
- Test database initialization tasks.
- GitLab CI `services` for PostgreSQL, Redis, MinIO, Vault, and similar dependencies.
- Coverage and junit artifact paths.
- Coverage thresholds and combined reports.

## Rules

- CI integration tests should use GitLab services rather than starting testcontainers inside the job.
- Keep service hostnames and ports in environment variables or fixtures.
- Test bodies must not contain CI-specific branching.
- CI jobs must preserve reports as artifacts.
- Prefer one task command that works locally and in CI with different environment values.
