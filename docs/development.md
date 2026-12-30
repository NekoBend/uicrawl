# Development

## Checks

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv run pytest
```

CI runs them on Linux and Windows with Python 3.12, 3.13 and 3.14. It also builds the wheel, installs it outside the checkout and compares its files with `src`. macOS is not tested in CI yet.

## Tests

The tests need no device and no adb: they talk to a fake adb server on a loopback port.

While a test runs, guards make it fail when it

- reaches another address;
- starts a program it does not expect;
- deletes, renames or truncates a file outside its own temporary folder;
- opens a file of this repository for writing.

Exceptions: the tool caches of the repository, the housekeeping folders `__pycache__` and `.pytest_cache` in it, and the files that Python's `tempfile` makes and removes in the system's temporary folder. What the guards do not see: a file outside the repository that a test opens for writing.

## Copied files

`tests/adbwire/`, `tests/conftest.py` and `tests/fake_device.py` are copies. The first line of each names the repository and the commit it comes from; `tests/test_pins.py` checks that this is the commit that `pyproject.toml` requires. Change such a file where it comes from.

## History

The older commits of `src/uicrawl`, `tests` and `docs` come from the uiprobe repository, where uicrawl began.
