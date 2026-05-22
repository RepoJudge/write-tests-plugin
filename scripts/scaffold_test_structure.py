#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from _test_scaffold import ensure_dir, plugin_list_content, tests_root, write_file


def scaffold(root: Path, tests_dir: str, *, force: bool, dry_run: bool) -> list[str]:
    base = tests_root(root, tests_dir)
    actions = [
        ensure_dir(base / "fixtures" / "entities", dry_run=dry_run),
        ensure_dir(base / "fixtures" / "containers", dry_run=dry_run),
        ensure_dir(base / "unit", dry_run=dry_run),
        ensure_dir(base / "integration", dry_run=dry_run),
        write_file(
            base / "conftest.py",
            'pytest_plugins = ["tests.fixtures"]\n',
            force=force,
            dry_run=dry_run,
        ),
        write_file(
            base / "fixtures" / "__init__.py",
            plugin_list_content(
                ["tests.fixtures.entities", "tests.fixtures.containers"]
            ),
            force=force,
            dry_run=dry_run,
        ),
        write_file(
            base / "fixtures" / "entities" / "__init__.py",
            plugin_list_content([]),
            force=force,
            dry_run=dry_run,
        ),
        write_file(
            base / "fixtures" / "containers" / "__init__.py",
            plugin_list_content([]),
            force=force,
            dry_run=dry_run,
        ),
    ]
    return actions


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--tests-dir", default="tests")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    for action in scaffold(
        args.root.resolve(),
        args.tests_dir,
        force=args.force,
        dry_run=args.dry_run,
    ):
        print(action)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
