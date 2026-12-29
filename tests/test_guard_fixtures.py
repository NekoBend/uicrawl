"""Every collected test runs under the guards of tests/adbwire/conftest.py.

A fixture of the same name in a test module or in a conftest.py below tests/
would replace a guard for the tests it covers. This compares, for each
collected test, the fixture that applies to it with the function defined there,
by identity. That the guards refuse and record what they should is checked in
tests/test_guards_refuse.py and tests/adbwire/test_file_guard.py.
"""

from __future__ import annotations

import pytest

from .adbwire import conftest as source

# The fixtures that arm the guards, autouse for every test.
GUARDS = frozenset(
    {
        "_clean_environment",
        "_guards",
        "_loopback_up",
        "blocked_attempts",
        "connections",
        "processes",
    }
)


def test_the_guard_fixtures_are_autouse_for_every_test(
    request: pytest.FixtureRequest,
) -> None:
    assert set(request.fixturenames) >= GUARDS


def test_every_collected_test_runs_the_guards_of_the_conftest(
    request: pytest.FixtureRequest,
) -> None:
    # Each collected test (of this run) gets each guard fixture, and the one
    # that applies to it is the very function of tests/adbwire/conftest.py.
    functions = {name: getattr(source, name)._get_wrapped_function() for name in GUARDS}
    items = request.session.items
    assert request.node in items
    wrong = {}
    for item in items:
        assert isinstance(item, pytest.Function)
        definitions = item._fixtureinfo.name2fixturedefs
        for name in GUARDS:
            closest = definitions[name][-1].func if name in definitions else None
            if name not in item.fixturenames or closest is not functions[name]:
                wrong[item.nodeid, name] = closest
    assert wrong == {}
