"""The tests run the uicrawl of this checkout, not a copy that is installed.

A dependency that also holds a package named uicrawl, or a wheel of an earlier
version, would be imported in its place without any other test failing.
"""

from __future__ import annotations

import importlib.metadata
import importlib.util
import pkgutil
from pathlib import Path

import uicrawl

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "src" / "uicrawl"


def test_uicrawl_is_imported_from_this_checkout() -> None:
    assert uicrawl.__file__ is not None
    assert Path(uicrawl.__file__).resolve() == PACKAGE / "__init__.py"
    assert [Path(p).resolve() for p in uicrawl.__path__] == [PACKAGE]


def test_every_module_is_found_in_this_checkout() -> None:
    names = [m.name for m in pkgutil.walk_packages(uicrawl.__path__, "uicrawl.")]
    assert "uicrawl.crawl_driver.send" in names
    for name in names:
        spec = importlib.util.find_spec(name)
        assert spec is not None
        assert spec.origin is not None
        assert Path(spec.origin).resolve().is_relative_to(PACKAGE), name


def test_no_other_distribution_holds_uicrawl() -> None:
    holders = importlib.metadata.packages_distributions().get("uicrawl", [])
    assert set(holders) <= {"uicrawl"}
