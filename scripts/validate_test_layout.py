#!/usr/bin/env python3
from __future__ import annotations

import argparse
import ast
from dataclasses import dataclass
from pathlib import Path

from _test_scaffold import tests_root


TYPE_MARKERS = {"unit", "integration"}
RESERVED_MARKERS = TYPE_MARKERS | {
    "asyncio",
    "parametrize",
    "skip",
    "skipif",
    "xfail",
    "usefixtures",
}


@dataclass(frozen=True)
class Problem:
    path: Path
    test_name: str
    message: str

    def format(self, root: Path) -> str:
        return f"{self.path.relative_to(root)}::{self.test_name}: {self.message}"


def marker_from_expr(expr: ast.AST) -> str | None:
    if isinstance(expr, ast.Call):
        expr = expr.func
    if (
        isinstance(expr, ast.Attribute)
        and isinstance(expr.value, ast.Attribute)
        and isinstance(expr.value.value, ast.Name)
        and expr.value.value.id == "pytest"
        and expr.value.attr == "mark"
    ):
        return expr.attr
    return None


def markers_from_decorators(decorators: list[ast.expr]) -> set[str]:
    return {
        marker
        for decorator in decorators
        if (marker := marker_from_expr(decorator)) is not None
    }


def markers_from_pytestmark(node: ast.Assign) -> set[str]:
    if not any(isinstance(target, ast.Name) and target.id == "pytestmark" for target in node.targets):
        return set()
    values = node.value.elts if isinstance(node.value, ast.List | ast.Tuple) else [node.value]
    return {marker for value in values if (marker := marker_from_expr(value)) is not None}


def module_markers(module: ast.Module) -> set[str]:
    markers: set[str] = set()
    for node in module.body:
        if isinstance(node, ast.Assign):
            markers.update(markers_from_pytestmark(node))
    return markers


def iter_test_functions(module: ast.Module) -> list[tuple[str, set[str]]]:
    tests: list[tuple[str, set[str]]] = []
    base_markers = module_markers(module)
    for node in module.body:
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and node.name.startswith("test_"):
            tests.append((node.name, base_markers | markers_from_decorators(node.decorator_list)))
        if isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
            class_markers = base_markers | markers_from_decorators(node.decorator_list)
            for child in node.body:
                if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef) and child.name.startswith("test_"):
                    tests.append((f"{node.name}.{child.name}", class_markers | markers_from_decorators(child.decorator_list)))
    return tests


def expected_kind(path: Path, tests_base: Path) -> str | None:
    try:
        relative = path.relative_to(tests_base)
    except ValueError:
        return None
    parts = relative.parts
    if not parts:
        return None
    if parts[0] in TYPE_MARKERS:
        return parts[0]
    return None


def validate_file(path: Path, root: Path, tests_base: Path) -> list[Problem]:
    expected = expected_kind(path, tests_base)
    if expected is None:
        return []
    try:
        module = ast.parse(path.read_text(), filename=str(path))
    except SyntaxError as exc:
        return [Problem(path, "<module>", f"syntax error: {exc.msg}")]

    problems: list[Problem] = []
    for test_name, markers in iter_test_functions(module):
        if expected not in markers:
            problems.append(Problem(path, test_name, f"missing {expected} marker"))
        if not (markers - RESERVED_MARKERS):
            problems.append(Problem(path, test_name, "missing business marker"))
    return problems


def validate(root: Path, tests_dir: str) -> list[Problem]:
    base = tests_root(root, tests_dir)
    if not base.exists():
        return [Problem(base, "<tests>", "tests directory does not exist")]
    problems: list[Problem] = []
    for path in sorted(base.rglob("*.py")):
        if path.name == "__init__.py" or path.name == "conftest.py":
            continue
        problems.extend(validate_file(path, root, base))
    return problems


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--tests-dir", default="tests")
    args = parser.parse_args()

    root = args.root.resolve()
    problems = validate(root, args.tests_dir)
    for problem in problems:
        print(problem.format(root))
    if problems:
        print(f"{len(problems)} layout problem(s) found")
        return 1
    print("test layout ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
