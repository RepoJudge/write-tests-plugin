#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from _test_scaffold import tests_root, to_snake, write_file


VALID_KINDS = {"unit", "integration"}


def test_template(kind: str, marker: str, action: str, entity: str) -> str:
    test_name = f"test_{to_snake(action)}_{to_snake(entity)}_scenario"
    return (
        "from __future__ import annotations\n\n"
        "import pytest\n\n\n"
        f"@pytest.mark.{kind}\n"
        f"@pytest.mark.{to_snake(marker)}\n"
        f"async def {test_name}() -> None:\n"
        "    # Arrange\n\n"
        "    # Act\n\n"
        "    # Assert\n"
        '    raise NotImplementedError("Fill test scenario")\n'
    )


def create_test_module(
    root: Path,
    tests_dir: str,
    *,
    kind: str,
    entity: str,
    action: str,
    case: str,
    marker: str,
    force: bool,
    dry_run: bool,
) -> str:
    if kind not in VALID_KINDS:
        msg = f"kind must be one of: {', '.join(sorted(VALID_KINDS))}"
        raise ValueError(msg)
    filename = f"{to_snake(case)}.py"
    path = tests_root(root, tests_dir) / kind / to_snake(entity) / to_snake(action) / filename
    return write_file(
        path,
        test_template(kind, marker, action, entity),
        force=force,
        dry_run=dry_run,
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--tests-dir", default="tests")
    parser.add_argument("--kind", required=True, choices=sorted(VALID_KINDS))
    parser.add_argument("--entity", required=True)
    parser.add_argument("--action", required=True)
    parser.add_argument("--case", required=True)
    parser.add_argument("--marker")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    print(
        create_test_module(
            args.root.resolve(),
            args.tests_dir,
            kind=args.kind,
            entity=args.entity,
            action=args.action,
            case=args.case,
            marker=args.marker or args.entity,
            force=args.force,
            dry_run=args.dry_run,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
