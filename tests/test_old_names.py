"""The names that uicrawl had inside uiprobe resolve here, and no longer there.

uiprobe's Python page lists them for code written against the earlier single
package. Most kept their path under `uicrawl`; `MOVED` holds the others.
"""

from __future__ import annotations

import importlib

import pytest

SAME = (
    "crawl_run",
    "CrawlResult",
    "Progress",
    "Policy",
    "Preview",
    "preview",
    "NotEmulatorError",
    "crawl",
    "crawl.actions",
    "crawl.engine",
    "crawl.prints",
    "crawl.rowpart",
    "crawl_driver",
    "crawl_driver.constants",
    "crawl_driver.driver",
    "crawl_driver.gate",
    "crawl_driver.helpers",
    "crawl_driver.loop",
    "crawl_driver.observe",
    "crawl_driver.person",
    "crawl_driver.run",
    "crawl_driver.send",
    "crawl_driver.state",
    "guards",
    "guards.constants",
    "guards.judge",
    "guards.matching",
    "guards.policy",
    "guards.scroll",
    "guards.switchrows",
    "guards.tree",
    "guards.words",
    "crawl_preview",
    "crawl_tree",
    "also_target",
    "runlog",
    "settings",
    "htmlfile",
    "desktop",
    "cli.crawl_dry",
    "cli.crawl_press",
    "cli.tree",
    "cli.tree_html",
    "cli.tree_texts",
)
MOVED = {
    "uiprobe.errors.NotEmulatorError": "uicrawl.NotEmulatorError",
    "uiprobe.cli.uicrawl_main": "uicrawl.cli.main",
}
NAMES = {f"uiprobe.{name}": f"uicrawl.{name}" for name in SAME} | MOVED


def resolve(name: str) -> object:
    """Import `name` as a module, or read it from the module around it."""
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError:
        module, _, attribute = name.rpartition(".")
        return getattr(importlib.import_module(module), attribute)


@pytest.mark.parametrize(("old", "new"), NAMES.items(), ids=NAMES)
def test_the_new_name_resolves_and_the_old_one_does_not(old: str, new: str) -> None:
    assert resolve(new) is not None
    with pytest.raises((AttributeError, ImportError)):
        resolve(old)


def test_the_list_is_whole() -> None:
    assert len(NAMES) == 46
