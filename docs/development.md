# Development

## Checks

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv run pytest
```

CI runs them on Linux and Windows with Python 3.12 to 3.15, but not on macOS. It also runs them with the free-threaded builds of 3.14 and 3.15, where a failed test is only a warning.

A separate job, with Python 3.12 on both systems, builds the wheel, installs it outside the checkout, starts the commands and compares the names of the package's files with `src/uicrawl`.

## Tests

pytest runs them in four processes. `uv run pytest -n 0` runs them in one; add `--pdb` for the debugger.

The tests need no device and no adb: they talk to a fake adb server on a loopback port.

Guards make a test fail when it

- tries to connect outside the loopback addresses, or to a port that the test has not allowed;
- starts a program it does not expect;
- deletes, renames or truncates a file outside its own temporary folder;
- opens a file of this repository for writing.

Exceptions:

- Deleting, renaming and truncating: `__pycache__` and `.pytest_cache` in the repository.
- Deleting only: a file whose name matches `tmp[a-z0-9_]{8}`, directly in the system's temporary folder.
- Opening for writing: the test's own temporary folder, wherever it is; in the repository the known caches of the tools, and names that begin with `.coverage`.

What the guards do not see:

- a file outside the repository that a test opens for writing;
- what a fixture of a class, a module or the session does: they usually run outside the per-test `_guards` fixture.

The exact rules stand in [tests/adbwire/conftest.py](../tests/adbwire/conftest.py).

## Copied files

- `tests/adbwire/`, `tests/conftest.py`, `tests/fake_device.py` and `tests/clip_device.py` are copies.
- The first line of each names the repository and the commit it comes from. `tests/test_pins.py` checks that this is the pinned commit: `pyproject.toml` names it, or names the tag of a version whose commit stands in `uv.lock`.
- Change such a file where it comes from.
- What only the tests of uicrawl share stands in `conftest.py` at the top of the repository.

## Installed packages

`tests/test_pins.py` also compares the packages that `uv.lock` takes from a git repository with what is installed. It reads the commit that the installer recorded (`vcs_info.commit_id` in `direct_url.json`), not the code that is imported.

- It fails when an installed package records another commit than the lock, or none. That can be an environment from before the lock changed, a tag that was moved and that another installer resolved, or an install from a local folder, such as an editable checkout of uiprobe, which records no commit.
- After `uv sync --locked` the commits in the project's environment agree, also when a tag was moved: uv installs the locked commit.
- A package is not compared when Python finds no metadata of it, for example when only its source folder is on `PYTHONPATH`. (A `*.egg-info` folder there counts as metadata, without a commit.) When all the others agree, the test is skipped and the reason names the package.

An environment that is far off can already fail while `conftest.py` is loaded. This runs the comparison alone. Start it at the top of the repository, with the `python` of the environment in question; that environment needs pytest and nothing else. `PYTEST_ADDOPTS` must not be set:

```sh
python -m pytest -o addopts= --noconftest -rs tests/test_pins.py::test_the_installed_packages_are_the_locked_commits
```

Plain `uv run` can hide a difference: it may update `uv.lock`, and it syncs the project's environment, before pytest starts. `--no-sync` leaves out both.

## History

The older commits of `src/uicrawl`, `tests` and `docs` come from the uiprobe repository, where uicrawl began.
