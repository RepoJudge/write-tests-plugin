# CI Reference

## Required reports

Every CI test job should publish:

- `reports/coverage.xml` for coverage reporting.
- `reports/junit.xml` for test result and duration analysis.

Recommended command (same as GitLab — `task` keeps providers symmetric):

```bash
uv run --group test pytest . \
  -v \
  --disable-warnings \
  --cov=. \
  --cov-report=xml:reports/coverage.xml \
  --cov-report=term-missing \
  --junit-xml=reports/junit.xml \
  --cov-fail-under=80
```

GitHub Actions has no equivalent of GitLab's `coverage:` regex. Enforce the
threshold inside pytest with `--cov-fail-under` (or via `pyproject.toml` /
`.coveragerc`). Do not leave the threshold implicit.

## Service container addressing — read this first

GitHub Actions `services:` behaves differently depending on where the job runs:

- **Job runs in `container:`** — service keys (`test-db`, `test-redis`, ...) resolve as DNS names on the user-defined Docker network. Use them directly as hostnames. **This matches the GitLab example and is what the workflow below uses.**
- **Job runs on a standard runner (no `container:`)** — services are only reachable via `localhost:<host-port>`. You must declare `ports:` on each service and bind to a known host port. Service aliases are NOT resolvable.

If you want one `task backend:test/ci` command to work locally, on GitLab, and
on GitHub without env juggling, run the GitHub job inside a `container:`.

## Workflow file

`.github/workflows/test.yml`:

```yaml
name: Test backend

on:
  pull_request:
  push:
    branches: [main]

concurrency:
  group: test-backend-${{ github.ref }}
  cancel-in-progress: true

jobs:
  test-backend:
    runs-on: ubuntu-latest
    container:
      image: python:3.11-slim
    services:
      test-db:
        image: postgres:15
        env:
          POSTGRES_USER: postgres
          POSTGRES_PASSWORD: postgres
          POSTGRES_DB: streamio
        options: >-
          --health-cmd "pg_isready -U postgres"
          --health-interval 5s
          --health-timeout 5s
          --health-retries 10
      test-redis:
        image: redis:7.4-alpine
        options: >-
          --health-cmd "redis-cli ping"
          --health-interval 5s
          --health-timeout 5s
          --health-retries 10
      test-minio:
        image: quay.io/minio/minio
        env:
          MINIO_ROOT_USER: minioadmin
          MINIO_ROOT_PASSWORD: minioadmin
        options: >-
          --health-cmd "curl -f http://localhost:9000/minio/health/live"
          --health-interval 5s
          --health-timeout 5s
          --health-retries 10
      test-vault:
        image: hashicorp/vault:1.18
        env:
          VAULT_DISABLE_MLOCK: "true"
          VAULT_DEV_ROOT_TOKEN_ID: dev-token
          VAULT_DEV_LISTEN_ADDRESS: 0.0.0.0:8200
    steps:
      - uses: actions/checkout@v4

      - name: Install uv
        uses: astral-sh/setup-uv@v3
        with:
          enable-cache: true

      - name: Install task
        run: |
          sh -c "$(curl -sSL https://taskfile.dev/install.sh)" -- -d -b /usr/local/bin

      - name: Run tests
        run: task backend:test/ci

      - name: Upload coverage
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: coverage
          path: backend/reports/coverage.xml
          retention-days: 30

      - name: Upload junit
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: junit
          path: backend/reports/junit.xml
          retention-days: 30

      - name: Publish test results
        if: always()
        uses: dorny/test-reporter@v1
        with:
          name: pytest
          path: backend/reports/junit.xml
          reporter: java-junit
```

Key points:

- `container: image: python:3.11-slim` makes `services:` reachable by alias — the same hostnames the local `task` and GitLab pipeline already use.
- `concurrency.cancel-in-progress: true` is the GitHub analogue of GitLab's `interruptible: true`.
- `dorny/test-reporter` renders the junit file as a GitHub check. Swap for `EnricoMi/publish-unit-test-result-action` if you want PR comments instead.
- `if: always()` on the upload/report steps keeps artifacts on test failures.
- Vault's image is launched in dev mode through env vars (`VAULT_DEV_ROOT_TOKEN_ID`, `VAULT_DEV_LISTEN_ADDRESS`) because GitHub `services:` does not accept a `command:` override the way GitLab does.

## Task command

The CI task is identical to the GitLab one — that is the point of going through `task`:

```yaml
backend:test/ci:
  env:
    DB_DSN: postgresql+asyncpg://postgres:postgres@test-db:5432/streamio
    DB_SCHEMA: streamio
    S3_ACCESS_KEY_ID: minioadmin
    S3_SECRET_ACCESS_KEY: minioadmin
    S3_ENDPOINT_URL: http://test-minio:9000
    VAULT_URL: http://test-vault:8200
    VAULT_TOKEN: dev-token
    REDIS_DSN: redis://test-redis:6379/0
  cmds:
    - mkdir -p reports
    - uv run --group test python scripts/prepare_test_dependencies.py
    - uv run --group test pytest . -v --disable-warnings --cov=. --cov-report=xml:reports/coverage.xml --cov-report=term-missing --junit-xml=reports/junit.xml --cov-fail-under=80 {{.CLI_ARGS}}
```

Keep service-specific addresses in fixtures and environment variables. Test functions should not contain Docker, hostname, or CI-specific branching.

## Standard runner variant (no `container:`)

If you cannot run the job inside a container (e.g. you need `setup-python` caching tied to the host, or actions that require host-level access), bind ports and reach services via `localhost`:

```yaml
services:
  test-db:
    image: postgres:15
    env:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: streamio
    ports:
      - 5432:5432
```

Then override the task env in the workflow step so the local hostnames switch to `localhost`:

```yaml
- name: Run tests
  env:
    DB_DSN: postgresql+asyncpg://postgres:postgres@localhost:5432/streamio
    REDIS_DSN: redis://localhost:6379/0
    S3_ENDPOINT_URL: http://localhost:9000
    VAULT_URL: http://localhost:8200
  run: task backend:test/ci
```

Prefer the `container:` variant when you can — it keeps the env identical across local, GitLab, and GitHub runs.

## Local Docker Compose pattern

The local workflow is provider-agnostic — same `compose/infra`, `backend/integration-tests`, and `test-db/init` tasks as the GitLab setup. See those examples for the local layout; reuse them unchanged.
