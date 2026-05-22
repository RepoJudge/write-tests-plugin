#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from _test_scaffold import register_entity_plugin, tests_root, to_snake, write_file


FACTORY_IMPORTS = {
    "pydantic": "from polyfactory.factories.pydantic_factory import ModelFactory",
    "sqlalchemy": "from polyfactory.factories.sqlalchemy_factory import SQLAlchemyFactory",
    "dataclass": "from polyfactory.factories.dataclass_factory import DataclassFactory",
}

FACTORY_BASES = {
    "pydantic": "ModelFactory",
    "sqlalchemy": "SQLAlchemyFactory",
    "dataclass": "DataclassFactory",
}


def factory_template(model: str, import_from: str, factory_kind: str) -> str:
    base = FACTORY_BASES[factory_kind]
    factory_name = f"{model}Factory"
    fixture_name = f"{to_snake(model)}_factory"
    return (
        "from __future__ import annotations\n\n"
        "import pytest\n"
        f"{FACTORY_IMPORTS[factory_kind]}\n\n"
        f"from {import_from} import {model}\n\n\n"
        f"class {factory_name}({base}[{model}]):\n"
        f"    __model__ = {model}\n\n\n"
        "@pytest.fixture\n"
        f"def {fixture_name}() -> type[{factory_name}]:\n"
        f"    return {factory_name}\n"
    )


def create_entity_factory(
    root: Path,
    tests_dir: str,
    *,
    model: str,
    import_from: str,
    factory_kind: str,
    force: bool,
    dry_run: bool,
) -> list[str]:
    module_name = to_snake(model)
    base = tests_root(root, tests_dir) / "fixtures" / "entities"
    factory_path = base / f"{module_name}.py"
    init_path = base / "__init__.py"
    return [
        write_file(
            factory_path,
            factory_template(model, import_from, factory_kind),
            force=force,
            dry_run=dry_run,
        ),
        register_entity_plugin(init_path, module_name, dry_run=dry_run),
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--tests-dir", default="tests")
    parser.add_argument("--model", required=True)
    parser.add_argument("--import-from", default="src.models")
    parser.add_argument(
        "--factory-kind",
        choices=sorted(FACTORY_IMPORTS),
        default="pydantic",
    )
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    for action in create_entity_factory(
        args.root.resolve(),
        args.tests_dir,
        model=args.model,
        import_from=args.import_from,
        factory_kind=args.factory_kind,
        force=args.force,
        dry_run=args.dry_run,
    ):
        print(action)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
