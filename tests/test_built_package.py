"""The wheel holds the package and the program that the tests run."""

from __future__ import annotations

import tomllib
from pathlib import Path

import uicrawl.cli

ROOT = Path(__file__).resolve().parent.parent
PYPROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


def test_the_package_built_is_the_only_one_in_src() -> None:
    built = PYPROJECT["tool"]["uv"]["build-backend"]["module-name"]
    folders = sorted(p.parent.name for p in (ROOT / "src").glob("*/__init__.py"))
    assert folders == [built] == ["uicrawl"]


def test_the_program_installed_is_the_one_tested() -> None:
    assert PYPROJECT["project"]["scripts"] == {"uicrawl": "uicrawl.cli:main"}
    assert callable(uicrawl.cli.main)
