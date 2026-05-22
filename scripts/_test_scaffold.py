from __future__ import annotations

import re
from pathlib import Path


def to_snake(value: str) -> str:
    value = value.replace("-", "_").replace(" ", "_")
    value = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", value)
    value = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", value)
    value = re.sub(r"[^a-zA-Z0-9_]+", "_", value)
    value = re.sub(r"_+", "_", value)
    return value.strip("_").lower()


def tests_root(root: Path, tests_dir: str = "tests") -> Path:
    return root / tests_dir


def write_file(path: Path, content: str, *, force: bool, dry_run: bool) -> str:
    if path.exists() and not force:
        return f"skip existing {path}"
    if dry_run:
        return f"would write {path}"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    return f"wrote {path}"


def ensure_dir(path: Path, *, dry_run: bool) -> str:
    if dry_run:
        return f"would create {path}"
    path.mkdir(parents=True, exist_ok=True)
    return f"created {path}"


def plugin_list_content(plugins: list[str]) -> str:
    if not plugins:
        return "pytest_plugins = []\n"
    lines = ["pytest_plugins = ["]
    lines.extend(f'    "{plugin}",' for plugin in plugins)
    lines.append("]")
    return "\n".join(lines) + "\n"


def read_entity_plugins(init_path: Path) -> list[str]:
    if not init_path.exists():
        return []
    return sorted(set(re.findall(r'"(tests\.fixtures\.entities\.[^"]+)"', init_path.read_text())))


def register_entity_plugin(init_path: Path, module_name: str, *, dry_run: bool) -> str:
    plugins = read_entity_plugins(init_path)
    plugin = f"tests.fixtures.entities.{module_name}"
    if plugin not in plugins:
        plugins.append(plugin)
    return write_file(
        init_path,
        plugin_list_content(sorted(plugins)),
        force=True,
        dry_run=dry_run,
    )
