---
name: test-architecture
description: Use when designing, reviewing, or fixing test layout, pytest marker strategy, unit/integration separation, or test file placement.
compatibility: Works with Python backend services, Python libraries, and TypeScript component/function tests
allowed-tools: Bash Read Write
---

# Test Architecture

Use this skill to make test structure predictable before writing or moving tests.

## Quick Start

1. Read [Architecture Reference](references/ARCHITECTURE.md).
2. Check whether the project already has `tests/unit`, `tests/integration`, fixtures, and business markers.
3. Use `scripts/scaffold_test_structure.py` when creating the baseline layout.
4. Use `scripts/validate_test_layout.py` when reviewing an existing layout.
5. Keep local conventions when they are compatible with the team standard.
6. If fixture or container implementation is needed, use `test-fixtures-infra`.
7. If CI or task commands are needed, use `test-ci-setup` (routes to GitLab or GitHub).

## Decisions This Skill Owns

- Where Python and TypeScript tests live.
- How `tests/` is split into `unit`, `integration`, `fixtures`, and container infrastructure.
- When to use `act.py`, `error.py`, or a named scenario file.
- Which markers must be registered and applied.
- Whether a test belongs in unit or integration scope.
- Review checklist for test placement, markers, isolation, and CI expectations.

## Rules

- Backend services and Python libraries use a separate `tests/` directory.
- TypeScript component/function tests may live next to the component as `{ComponentName}.test.ts`.
- Use `act.py` for happy paths and main business scenarios.
- Use `error.py` for errors, edge cases, invalid data, and missing permissions.
- Use descriptive files such as `with_pagination.py` for complex named scenarios.
- Register all pytest markers and use `--strict-markers`.
- Do not mix unit and integration approaches in one test.

## Scripts

```bash
python scripts/scaffold_test_structure.py --root .
python scripts/scaffold_test_structure.py --root . --dry-run
python scripts/validate_test_layout.py --root .
```

Use `--force` only when replacing existing generated files is intentional.
