# Split `test-ci-setup` into GitLab and GitHub skills

## Goal

Replace the single GitLab-only `test-ci-setup` skill with a router skill and two
provider-specific skills so the plugin supports both GitLab CI and GitHub
Actions without forcing the consumer to pick the right examples manually.

## Scope

In scope:

- Three skills under `skills/`: `test-ci-setup` (router), `test-ci-setup-gitlab`,
  `test-ci-setup-github`.
- Cross-reference updates in `write-tests`, `test-architecture`, and
  `references/PATTERNS.md`.
- GitHub Actions reference targeting the same stack as the existing GitLab
  example: Python + `uv` + `task`, Postgres / Redis / MinIO / Vault as services,
  `coverage.xml` + `junit.xml` artifacts.

Out of scope:

- Other CI providers (CircleCI, Buildkite, Jenkins, Drone).
- Changes to non-CI skills' content beyond the cross-reference edits.
- Adding new `task` commands. The same `backend:test/ci` task is reused.

## Final file layout

```
skills/
├── test-ci-setup/
│   └── SKILL.md                       # router only
├── test-ci-setup-gitlab/
│   ├── SKILL.md
│   └── references/CI.md
└── test-ci-setup-github/
    ├── SKILL.md
    └── references/CI.md
```

`plugin.json` does not need editing — both `.claude-plugin/plugin.json` and
`.codex-plugin/plugin.json` autoload skills from `./skills/`.

## Skill contracts

### `test-ci-setup` (router)

- `description`: triggers on generic "CI setup for tests" requests, mentions
  GitLab and GitHub.
- Body is short: detect provider by repo signal and delegate.
  - `.gitlab-ci.yml` present → use `test-ci-setup-gitlab`.
  - `.github/workflows/` present → use `test-ci-setup-github`.
  - Both present → ask the user which provider runs the test job.
  - Neither present → ask the user.
- No YAML examples. No coverage/junit rules. Those live in the leaf skills.

### `test-ci-setup-gitlab`

- `description` narrowed to GitLab CI.
- `SKILL.md` body = current `test-ci-setup/SKILL.md` body (rules and decisions
  are provider-agnostic for the existing GitLab example).
- `references/CI.md` = current `references/CI.md` verbatim.

### `test-ci-setup-github`

- `description` narrowed to GitHub Actions.
- `SKILL.md` mirrors the GitLab one's structure: Quick Start, Decisions, Rules.
- `references/CI.md` contains the GitHub Actions equivalent:
  - Workflow file at `.github/workflows/test.yml` with one job that runs
    `task backend:test/ci`.
  - `services:` block defining `postgres`, `redis`, `minio`, `vault` with the
    same env vars as the GitLab example.
  - Note: services are only reachable by their service key when the job itself
    runs inside a `container:`. On standard runners, expose `ports:` and reach
    them via `localhost:<host-port>`. The reference defaults to
    `container: image: python:3.11-slim` so addresses match the GitLab example
    (`test-db`, `test-redis`, `test-minio`, `test-vault`) — keeps the `task`
    command identical across providers.
  - `actions/upload-artifact` for `reports/coverage.xml` and `reports/junit.xml`.
  - `dorny/test-reporter` for junit rendering in the PR UI.
  - `concurrency: cancel-in-progress: true` as the analogue of GitLab's
    `interruptible: true`.
  - Coverage threshold enforced via `--cov-fail-under` (no GitLab-style
    `coverage:` regex on GitHub).
  - `uv` cache via `actions/setup-python` or `astral-sh/setup-uv` cache hooks.

## Cross-reference edits

- `skills/write-tests/SKILL.md:47` — replace the `test-ci-setup` line to read
  "GitLab CI and GitHub Actions router; delegates to the provider-specific
  skill".
- `skills/write-tests/references/PATTERNS.md:3` — same wording adjustment.
- `skills/test-architecture/SKILL.md:20` — same wording adjustment.

The router skill name `test-ci-setup` stays unchanged, so existing references
keep resolving.

## Non-goals / risks

- Do not duplicate rules across the two leaf skills. Both copies stay in sync
  by construction because the GitLab body is taken verbatim and the GitHub body
  follows the same headings.
- Do not introduce a new `task` command for GitHub. The whole point of the
  shared task is that one command works for both providers.
- The GitHub `services` quirk (only reachable by alias when job runs in a
  `container:`) is the most common foot-gun and must be called out in the
  reference, not left implicit.

## Verification

- `find skills -name SKILL.md` lists the three expected files.
- `grep -rn 'test-ci-setup' skills/` shows only the new router description and
  the updated cross-references, no stale wording about GitLab-only.
- Both provider references include `task backend:test/ci`, `reports/coverage.xml`,
  `reports/junit.xml`.
