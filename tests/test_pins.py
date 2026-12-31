"""One commit of each dependency is required, locked and copied from.

The shared test parts are copies whose first line names the repository and the
commit. A dependency that moves on without them would be tested with the fake
device and the guards of another version.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = re.compile(
    r"(\w+) @ git\+https://github\.com/NekoBend/(\w+)\.git@([0-9a-f]{40})"
)
COPIED = re.compile(
    r"# Copied from NekoBend/(\w+), tests/[\w/]+\.py, commit ([0-9a-f]{40})\."
)
FOLDER = ROOT / "tests" / "adbwire"


def required() -> dict[str, str]:
    """The commit that pyproject.toml pins of each dependency."""
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    found = {}
    for requirement in tomllib.loads(text)["project"]["dependencies"]:
        match = REQUIRED.fullmatch(requirement)
        assert match, requirement
        assert match[1] == match[2]
        found[match[1]] = match[3]
    return found


def copies() -> dict[str, tuple[str, str]]:
    """The repository and the commit that each copied file names."""
    found = {}
    for path in sorted((ROOT / "tests").rglob("*.py")):
        first = path.read_text(encoding="utf-8").partition("\n")[0]
        match = COPIED.fullmatch(first)
        if match:
            found[path.relative_to(ROOT / "tests").as_posix()] = (match[1], match[2])
    return found


def test_the_lock_holds_the_required_commits() -> None:
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    sources = {p["name"]: p["source"].get("git", "") for p in lock["package"]}
    pins = required()
    assert set(pins) == {"adbwire", "stateset", "uidrive", "uiprobe"}
    [own] = [p for p in lock["package"] if p["name"] == "uicrawl"]
    asked = {r["name"]: r["git"] for r in own["metadata"]["requires-dist"]}
    assert set(asked) == set(pins)
    for name, commit in pins.items():
        assert sources[name].endswith(f"?rev={commit}#{commit}"), sources[name]
        assert asked[name].endswith(f"?rev={commit}"), asked[name]


def test_every_copy_is_from_a_required_commit() -> None:
    pins = required()
    found = copies()
    assert {
        "conftest.py",
        "clip_device.py",
        "fake_device.py",
        "adbwire/offline_rules.py",
    } <= set(found)
    assert {name: pins[repository] for name, (repository, _) in found.items()} == {
        name: commit for name, (_, commit) in found.items()
    }


def test_every_file_of_the_shared_folder_is_a_copy() -> None:
    files = {f"adbwire/{path.name}" for path in FOLDER.glob("*.py")}
    assert files <= set(copies())
