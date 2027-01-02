"""One commit of each dependency is required, locked and copied from.

pyproject.toml names the commit, or the tag of a version; then uv.lock says which
commit that is.

The shared test parts are copies whose first line names the repository and the
commit. A dependency that moves on without them would be tested with the fake
device and the guards of another version.
"""

from __future__ import annotations

import json
import re
import tomllib
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
# A commit, or the tag of a version: uv.lock says which commit a tag named.
REQUIRED = re.compile(
    r"(\w+) @ git\+https://github\.com/NekoBend/(\w+)\.git"
    r"@([0-9a-f]{40}|v[0-9][0-9a-z.]*)"
)
COPIED = re.compile(
    r"# Copied from NekoBend/(\w+), tests/[\w/]+\.py, commit ([0-9a-f]{40})\."
)
FOLDER = ROOT / "tests" / "adbwire"
# Where each copy comes from; the other files of the shared folder: adbwire.
HOMES = {
    "conftest.py": "uiprobe",
    "clip_device.py": "uidrive",
    "fake_device.py": "uiprobe",
    "adbwire/offline_rules.py": "uiprobe",
}


def required() -> dict[str, str]:
    """The commit or the tag that pyproject.toml pins of each dependency."""
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    found = {}
    for requirement in tomllib.loads(text)["project"]["dependencies"]:
        match = REQUIRED.fullmatch(requirement)
        assert match, requirement
        assert match[1] == match[2]
        assert match[1] not in found, requirement
        found[match[1]] = match[3]
    return found


def locked() -> dict[str, dict]:
    """The packages of uv.lock by name; none may stand there twice."""
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    names = [package["name"] for package in lock["package"]]
    assert len(names) == len(set(names))
    return {package["name"]: package for package in lock["package"]}


def commits() -> dict[str, str]:
    """The commit that uv.lock holds of each dependency."""
    found = {}
    for name, pin in required().items():
        package = locked()[name]
        address, _, commit = package["source"]["git"].partition("#")
        assert address == f"https://github.com/NekoBend/{name}.git?rev={pin}"
        assert re.fullmatch(r"[0-9a-f]{40}", commit), commit
        # A pin is that very commit, or the tag of the locked version.
        assert pin in {commit, f"v{package['version']}"}
        found[name] = commit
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
    pins = required()
    assert set(commits()) == {"adbwire", "stateset", "uidrive", "uiprobe"}
    requires = locked()["uicrawl"]["metadata"]["requires-dist"]
    assert sorted((r["name"], r["git"]) for r in requires) == sorted(
        (name, f"https://github.com/NekoBend/{name}.git?rev={pin}")
        for name, pin in pins.items()
    )


def git_commits() -> dict[str, str]:
    """The commit of every package that uv.lock takes from a repository, also of
    one that only the dependencies require."""
    return {
        name: package["source"]["git"].partition("#")[2]
        for name, package in locked().items()
        if "git" in package["source"]
    }


@pytest.mark.parametrize("name", sorted(git_commits()))
def test_the_installed_package_is_the_locked_commit(name: str) -> None:
    """The tests run with what the lock names, also where a tag was moved.

    An installer writes the commit that it took into ``direct_url.json``
    (PEP 610). A package that is only on the import path is not installed.
    """
    try:
        text = distribution(name).read_text("direct_url.json")
    except PackageNotFoundError:
        pytest.skip(f"{name} is not installed")
    vcs = json.loads(text or "{}").get("vcs_info")
    assert vcs, f"{name} was not installed from its repository: no commit to compare"
    assert vcs["commit_id"] == git_commits()[name]


def test_every_copy_is_from_a_required_commit() -> None:
    pins = commits()
    found = copies()
    assert set(HOMES) <= set(found)
    for name, (repository, commit) in found.items():
        assert repository == HOMES.get(name, "adbwire"), name
        assert commit == pins[repository], name


def test_every_file_of_the_shared_folder_is_a_copy() -> None:
    files = {f"adbwire/{path.name}" for path in FOLDER.glob("*.py")}
    assert files <= set(copies())
