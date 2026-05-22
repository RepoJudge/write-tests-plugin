# CI Reference

## Required reports

Every CI test job should publish:

- `reports/coverage.xml` for coverage reporting.
- `reports/junit.xml` for test result and duration analysis.

Recommended command:

```bash
uv run --group test pytest . \
  -v \
  --disable-warnings \
  --cov=. \
  --cov-report=xml:reports/coverage.xml \
  --cov-report=term-missing \
  --junit-xml=reports/junit.xml
```

Set a project coverage threshold in coverage settings or pytest options. Do not leave the threshold implicit.
For example, use `--cov-fail-under=<minimum_percent>` or the equivalent coverage configuration.

## GitLab services

In GitLab CI, integration tests should use `services` instead of starting testcontainers inside the job:

```yaml
Test backend:
  stage: test
  variables:
    POSTGRES_USER: postgres
    POSTGRES_PASSWORD: postgres
    POSTGRES_DB: streamio
    MINIO_ROOT_USER: minioadmin
    MINIO_ROOT_PASSWORD: minioadmin
    VAULT_DISABLE_MLOCK: "true"
  services:
    - name: postgres:15
      alias: test-db
    - name: redis:7.4-alpine
      alias: test-redis
    - name: quay.io/minio/minio
      alias: test-minio
      command: ["server", "/data", "--console-address", ":9001"]
    - name: hashicorp/vault:1.18
      alias: test-vault
      command:
        - server
        - -dev
        - -dev-listen-address=0.0.0.0:8200
        - -dev-root-token-id=dev-token
  coverage: /TOTAL.*? (100(?:\.0+)?\%|[1-9]?\d(?:\.\d+)?\%)$/
  script:
    - task backend:test/ci
  artifacts:
    when: always
    reports:
      coverage_report:
        coverage_format: cobertura
        path: backend/reports/coverage.xml
      junit: backend/reports/junit.xml
    paths:
      - backend/reports/junit.xml
      - backend/reports/coverage.xml
    expire_in: 30 days
  interruptible: true
```

## Task command

Put the CI test command behind a task so local and CI commands stay consistent:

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
    - uv run --group test pytest . -v --disable-warnings --cov=. --cov-report=xml:reports/coverage.xml --cov-report=term-missing --junit-xml=reports/junit.xml {{.CLI_ARGS}}
```

Keep service-specific addresses in fixtures and environment variables. Test functions should not contain Docker, hostname, or CI-specific branching.

## Local Docker Compose pattern

For local integration tests with prestarted infrastructure, use the `superset-fork` pattern: one task starts only infrastructure services, another task initializes the test database and runs pytest.

```yaml
compose/infra:
  desc: Up compose services for local development. Set --force to recreate containers.
  cmds:
    - |-
      if [[ "{{.CLI_FORCE}}" = "true" ]]; then
        docker compose down db redis
      fi
    - docker compose up -d db redis

backend/integration-tests:
  desc: Run backend integration tests. Use COVERAGE=true to generate code coverage report.
  cmds:
    - task: test-db/init
    - |-
      {{if eq .COVERAGE "true"}}
      COVERAGE_FILE=.coverage.integration pytest --disable-pytest-warnings -x --cov=src --cov-report=xml:coverage-integration.xml --junitxml=junit-integration.xml {{.CLI_ARGS | default "tests/integration"}}
      {{else}}
      pytest --disable-pytest-warnings -x {{.CLI_ARGS | default "tests/integration"}}
      {{end}}
  env:
    DB_DSN: postgresql+asyncpg://postgres:postgres@localhost:25432/service_test
    REDIS_DSN: redis://localhost:26379/0

test-db/init:
  desc: Initialize database for integration tests.
  cmds:
    - |-
      psql $DB_DSN <<< '
        drop schema if exists public cascade;
        create schema public;
      '
    - app db upgrade
    - app load-test-users
```

The useful parts are the separation of responsibilities:

- `compose/infra` starts reusable local dependencies.
- `backend/integration-tests` always prepares DB state before pytest.
- Coverage and junit output are controlled by one task flag.
- CI can reuse the same test task with service aliases and different env values.
