"""How the connections of the tests close, and how a failed one is shown in the
report of a failed test (see conftest.py at the top)."""

from __future__ import annotations

import errno
import socket
import struct
from http import HTTPStatus
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from adbwire import adb
from adbwire.adb import AdbClient, ServerAddress

if TYPE_CHECKING:
    from types import ModuleType

SERIAL = "emulator-5554"
# The number of a refused connection and its name, which differs on Windows.
REFUSED = f"{errno.ECONNREFUSED} {errno.errorcode[errno.ECONNREFUSED]}"


def linger(sock: socket.socket) -> tuple[bool, int]:
    """Whether `sock` lingers, and for how many seconds."""
    size = struct.calcsize("ii")
    raw = sock.getsockopt(socket.SOL_SOCKET, socket.SO_LINGER, size)
    on, seconds = struct.unpack("hh" if len(raw) == 4 else "ii", raw)
    return bool(on), seconds


def test_a_request_closes_with_a_reset(fake_adb) -> None:
    client = AdbClient(ServerAddress("127.0.0.1", fake_adb.port))
    with client._open() as sock:
        assert linger(sock) == (True, 0)


def test_a_stream_closes_the_usual_way_and_its_last_bytes_arrive(fake_adb) -> None:
    got: list[bytes | None] = []

    def handler(stream) -> None:
        got.extend((stream.read_line(), stream.read_line()))

    fake_adb.add_device(SERIAL)
    fake_adb.on_stream(SERIAL, "listen", handler)
    client = AdbClient(ServerAddress("127.0.0.1", fake_adb.port))
    with client.open_exec(SERIAL, "listen") as stream:
        assert linger(stream._sock)[0] is False
        stream.send(b"last")
    fake_adb.stop()  # waits for the handler
    assert got == [b"last", None]  # every byte, then the end of the input


def shared_parts(config: pytest.Config) -> ModuleType:
    """The conftest.py at the top, as pytest loaded it."""
    top = Path(__file__).resolve().parent.parent / "conftest.py"
    [found] = [
        plugin
        for plugin in config.pluginmanager.get_plugins()
        if getattr(plugin, "__file__", None) == str(top)
    ]
    return found


@pytest.mark.parametrize("fails", [True, False])
def test_a_failed_connection_is_in_the_report_of_a_failed_test(
    request, fake_adb, monkeypatch, fails
) -> None:
    shared = shared_parts(request.config)
    client = AdbClient(ServerAddress("127.0.0.1", fake_adb.port))
    client._open().close()

    def refused(*_args: object) -> None:
        raise ConnectionRefusedError(errno.ECONNREFUSED, "no SECRET \udcff")

    monkeypatch.setattr(adb, "_connect_sliced", refused)
    for _ in range(shared.SHOWN + 2):
        with pytest.raises(ConnectionRefusedError):
            client._open()
    call = pytest.CallInfo.from_call(lambda: 1 / (0 if fails else 1), "call")
    # Through pytest, as for the report of every test.
    report = request.node.ihook.pytest_runtest_makereport(item=request.node, call=call)
    assert report.failed is fails
    sections = dict(report.sections)
    if not fails:
        assert shared.TITLE not in sections
        return
    line = f"ConnectionRefusedError: {REFUSED}"
    assert sections[shared.TITLE].splitlines() == [line] * shared.SHOWN + ["and 2 more"]


@pytest.mark.parametrize(
    ("error", "text"),
    [
        (TimeoutError("timed out"), "TimeoutError: the client's time limit"),
        (OSError(errno.ENODEV, "no SECRET"), f"OSError: {errno.ENODEV} ENODEV"),
        (OSError(99999, "no SECRET"), "OSError: 99999 ?"),
        (OSError("no SECRET"), "OSError: ?"),
        (OSError("no SECRET", "no SECRET"), "OSError: ?"),
        # A number of another type can have a text of its own.
        (OSError(HTTPStatus.OK, "no SECRET"), "OSError: ?"),
    ],
)
def test_a_failed_connection_is_told_by_kind_and_number(request, error, text) -> None:
    assert shared_parts(request.config).describe(error) == text


@pytest.mark.parametrize(
    ("windows", "text"),
    [(5, f"{REFUSED}, Windows 5"), ("no SECRET", REFUSED), (HTTPStatus.OK, REFUSED)],
)
def test_the_windows_number_is_told_too(request, monkeypatch, windows, text) -> None:
    error = ConnectionRefusedError(errno.ECONNREFUSED, "no SECRET")
    monkeypatch.setattr(error, "winerror", windows, raising=False)
    assert (
        shared_parts(request.config).describe(error)
        == f"ConnectionRefusedError: {text}"
    )
