---
name: test-ci-setup
description: Use when configuring CI test jobs, services, coverage and junit reports. Routes to the provider-specific skill (GitLab CI or GitHub Actions).
compatibility: GitLab CI or GitHub Actions
allowed-tools: Bash Read
---

# Test CI Setup (router)

This skill picks the right provider-specific skill. It does not contain CI examples.

## How to choose

1. Look for provider signals in the repository:
   - `.gitlab-ci.yml` at the repo root → use [`test-ci-setup-gitlab`](../test-ci-setup-gitlab/SKILL.md).
   - `.github/workflows/*.yml` or `.github/workflows/*.yaml` → use [`test-ci-setup-github`](../test-ci-setup-github/SKILL.md).
2. If both exist, ask the user which CI provider runs the test pipeline before continuing.
3. If neither exists, ask the user which provider the project targets.

Both provider skills share the same task command (`task backend:test/ci`),
report paths (`reports/coverage.xml`, `reports/junit.xml`), and rules — only the
pipeline file format differs.

## Related skills

- `test-ci-setup-gitlab`: GitLab CI `services`, artifacts, coverage regex, `interruptible`.
- `test-ci-setup-github`: GitHub Actions workflow, `services:` addressing, `concurrency.cancel-in-progress`, junit reporter actions.
