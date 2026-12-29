"""Every package that the code imports is the standard library, the package
itself, or a dependency that pyproject.toml declares.

The package is the one the wheel is built from (`[tool.uv.build-backend]
module-name`). Every import statement under src counts, at the top of a
module, inside a function or for type checking only, by its top-level name;
a relative import stays inside the package. A declared dependency counts by
its distribution name, normalized as PEP 503 does, with ``-`` read as ``_``.
A package that a declared distribution holds beside its own is in `BESIDE`.
A requirement with an environment marker counts for nothing: the imports of
uicrawl hold on every system.
"""

from __future__ import annotations

import ast
import re
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PYPROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
OWN = PYPROJECT["tool"]["uv"]["build-backend"]["module-name"]
SOURCES = sorted((ROOT / "src" / OWN).rglob("*.py"))
# Packages inside another distribution -> that distribution. Each one goes from
# here when it is a distribution of its own and is declared as such.
BESIDE = {"stateset": "uiprobe", "uidrive": "uiprobe"}


def import_name(requirement: str) -> str:
    """Return the import name a requirement stands for: its normalized name."""
    match = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)", requirement)
    assert match, requirement
    return re.sub(r"[-_.]+", "_", match.group(1)).lower()


def declared() -> frozenset[str]:
    """The import names of the dependencies, and what `BESIDE` says they hold."""
    named = unconditional(PYPROJECT["project"]["dependencies"])
    return frozenset(named | {name for name, home in BESIDE.items() if home in named})


def unconditional(requirements: list[str]) -> frozenset[str]:
    """The import names of the requirements that hold in every environment."""
    return frozenset(import_name(r) for r in requirements if ";" not in r)


def top_level_imports(source: str) -> set[str]:
    """Return the top-level name of every absolute import in `source`."""
    found: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.add(node.module.split(".")[0])
    return found


def undeclared(source: str, allowed: frozenset[str]) -> list[str]:
    return sorted(
        name
        for name in top_level_imports(source)
        if name != OWN and name not in sys.stdlib_module_names and name not in allowed
    )


def test_the_package_is_one_name_and_its_sources_were_found() -> None:
    assert isinstance(OWN, str)
    assert ROOT / "src" / OWN / "__init__.py" in SOURCES


@pytest.mark.parametrize(
    "path", SOURCES, ids=lambda path: path.relative_to(ROOT / "src").as_posix()
)
def test_every_import_is_the_stdlib_the_package_or_declared(path: Path) -> None:
    assert undeclared(path.read_text(encoding="utf-8"), declared()) == []


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("import requests", ["requests"]),
        ("import os.path\nimport yaml", ["yaml"]),
        ("from attr import define", ["attr"]),
        ("def f():\n    import numpy as np", ["numpy"]),
        ("if TYPE_CHECKING:\n    from uiprobe.model import Screen", ["uiprobe"]),
        (f"import {OWN}x", [f"{OWN}x"]),
        ("from . import sibling\nfrom .x import y", []),
        (f"import {OWN}\nfrom {OWN}.errors import E", []),
        ("import os, sys, json\nfrom collections.abc import Mapping", []),
        ("from __future__ import annotations", []),
    ],
)
def test_the_check_finds_each_undeclared_import(source: str, expected: list[str]):
    assert undeclared(source, frozenset()) == expected


def test_beside_holds_only_packages_that_are_imported_and_not_declared() -> None:
    named = {import_name(r) for r in PYPROJECT["project"]["dependencies"]}
    imported: set[str] = set()
    for path in SOURCES:
        imported |= top_level_imports(path.read_text(encoding="utf-8"))
    assert set(BESIDE) <= imported
    assert not set(BESIDE) & named
    assert set(BESIDE.values()) <= named


def test_a_requirement_with_a_marker_declares_nothing() -> None:
    url = "git+https://example.invalid/x.git@0"
    windows = f"adbwire @ {url} ; sys_platform == 'win32'"
    assert unconditional([windows, f"uiprobe @ {url}"]) == {"uiprobe"}


def test_a_declared_dependency_lets_its_import_pass() -> None:
    assert undeclared("import some_lib", frozenset({"some_lib"})) == []
    assert import_name("Some-Lib>=1.0; python_version >= '3.12'") == "some_lib"
    assert import_name("pkg.name[extra] @ git+https://example.invalid/x") == "pkg_name"
