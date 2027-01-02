"""What every test of uicrawl shares beside the parts copied into tests/conftest.py."""

from __future__ import annotations

import errno
import os
import socket
import struct
from typing import TYPE_CHECKING

import pytest

from adbwire.adb import AdbClient

if TYPE_CHECKING:
    from collections.abc import Callable, Generator, Iterator

# `struct linger` holds two shorts on Windows and two ints elsewhere: on or off, and
# the seconds to wait. On with 0 seconds closes with a reset.
LINGER = "hh" if os.name == "nt" else "ii"
RESET = struct.pack(LINGER, 1, 0)
ORDERLY = struct.pack(LINGER, 0, 0)

# The connections to an adb server that failed in the running test. The message of
# the command that failed then does not give the reason.
FAILED_CONNECTS = pytest.StashKey[list[str]]()
SHOWN = 20
TITLE = "failed connections to an adb server"


def set_linger(sock: socket.socket, value: bytes) -> None:
    """Set how `sock` closes; when it cannot be set, close it and fail the test."""
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, value)
    except OSError as exc:
        sock.close()
        pytest.fail(f"SO_LINGER cannot be set: {exc}")


def describe(error: OSError) -> str:
    """The kind of `error`, its number with the name, and the number of Windows.

    Nothing else of it: a text can hold an address, and the logs of CI are public.
    """
    parts = []
    if isinstance(error.errno, int):
        parts.append(f"{error.errno} {errno.errorcode.get(error.errno, '?')}")
    elif isinstance(error, TimeoutError):
        parts.append("the client's time limit")  # the client gives it no number
    windows = getattr(error, "winerror", None)
    if isinstance(windows, int):
        parts.append(f"Windows {windows}")
    return f"{type(error).__name__}: {', '.join(parts) or '?'}"


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(
    item: pytest.Item,
) -> Generator[None, pytest.TestReport, pytest.TestReport]:
    """Show the failed connections in the report of a test that failed."""
    report = yield
    lines = item.stash.get(FAILED_CONNECTS, [])
    if report.failed and lines:
        more = [f"and {len(lines) - SHOWN} more"] if len(lines) > SHOWN else []
        report.sections.append((TITLE, "\n".join(lines[:SHOWN] + more)))
    return report


@pytest.fixture(autouse=True)
def _no_waiting_sockets(request: pytest.FixtureRequest) -> Iterator[None]:
    """Close the client's requests with a reset, so that none stays in TIME_WAIT.

    The suite opens more than 300,000 connections in minutes. Closed the usual way
    they fill the system's table of waiting sockets, and a new connection then failed
    now and then (timed out, or "address in use" on Windows). A request is closed only
    after its answer was read. A connection on which the client goes on sending (an
    exec stream, a file) closes the usual way: a reset could drop its last bytes.
    """
    open_request, open_service = AdbClient._open, AdbClient._open_service
    failed = request.node.stash.setdefault(FAILED_CONNECTS, [])

    def connect(client: AdbClient, timeout: float | None = None) -> socket.socket:
        try:
            sock = open_request(client, timeout)
        except OSError as error:
            failed.append(describe(error))
            raise
        set_linger(sock, RESET)
        return sock

    def service(
        client: AdbClient,
        serial: str,
        service: str,
        transport_id: int | None,
        before_send: Callable[[], None] | None,
    ) -> socket.socket:
        sock = open_service(client, serial, service, transport_id, before_send)
        set_linger(sock, ORDERLY)
        return sock

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(AdbClient, "_open", connect)
        patch.setattr(AdbClient, "_open_service", service)
        yield
