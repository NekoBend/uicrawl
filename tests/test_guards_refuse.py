"""The guards of tests/adbwire/conftest.py refuse and record what they should.

Each event is only announced with `sys.audit`, as Python announces the real
call, so nothing is started and nothing connects, also when a guard is broken.
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

import pytest

from .adbwire.conftest import NetworkAccessBlockedError, ProcessLaunchBlockedError
from .adbwire.helpers import allow_port

if TYPE_CHECKING:
    from collections.abc import Iterator

ELSEWHERE = ("192.0.2.1", 5037)
PROGRAM = ("/no/such/program", ["/no/such/program", "start-server"])


@pytest.fixture(autouse=True)
def _expect_blocked_attempts(blocked_attempts: list[str]) -> Iterator[None]:
    """These tests block on purpose; the guard fixture would fail them."""
    yield
    blocked_attempts.clear()


@pytest.mark.parametrize(
    ("event", "args"),
    [
        ("socket.connect", (None, ELSEWHERE)),
        ("socket.sendto", (None, ELSEWHERE)),
        ("socket.sendmsg", (None, ELSEWHERE)),
        ("socket.connect", (None, ("127.0.0.1", 1))),
        ("socket.getaddrinfo", ("example.com", 80, 0, 0, 0)),
        ("socket.gethostbyname", ("example.com",)),
    ],
)
def test_another_address_is_refused(event, args, blocked_attempts):
    with pytest.raises(NetworkAccessBlockedError):
        sys.audit(event, *args)
    assert len(blocked_attempts) == 1


@pytest.mark.parametrize(
    ("event", "args"),
    [
        ("subprocess.Popen", (*PROGRAM, None, {"ADB_MDNS": "0"})),
        ("os.posix_spawn", (*PROGRAM, {"ADB_MDNS": "0"})),
        ("os.system", ("true",)),
        ("os.exec", (*PROGRAM, None)),
        ("os.spawn", (0, *PROGRAM, None)),
        ("os.fork", ()),
        ("os.forkpty", ()),
    ],
)
def test_a_program_is_refused(event, args, blocked_attempts):
    with pytest.raises(ProcessLaunchBlockedError):
        sys.audit(event, *args)
    assert len(blocked_attempts) == 1


def test_a_port_that_the_test_opened_is_allowed_and_recorded(
    connections, blocked_attempts
):
    allow_port(45678)
    sys.audit("socket.connect", None, ("127.0.0.1", 45678))
    assert connections == [("127.0.0.1", 45678)]
    assert blocked_attempts == []
