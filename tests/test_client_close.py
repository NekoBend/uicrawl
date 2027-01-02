"""How the connections of the tests close, and how a failed one is shown in the
report of a failed test (see conftest.py at the top)."""

from __future__ import annotations

import socket
import struct
from pathlib import Path

import pytest

from adbwire.adb import AdbClient, ServerAddress

SERIAL = "emulator-5554"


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


@pytest.mark.parametrize("outcome", ["failed", "passed"])
def test_a_failed_connection_is_in_the_report_of_a_failed_test(
    request, fake_adb, outcome
) -> None:
    top = Path(__file__).resolve().parent.parent / "conftest.py"
    [shared] = [
        plugin
        for plugin in request.config.pluginmanager.get_plugins()
        if getattr(plugin, "__file__", None) == str(top)
    ]
    port = fake_adb.port
    client = AdbClient(ServerAddress("127.0.0.1", port))
    client._open().close()
    fake_adb.stop()
    with pytest.raises(ConnectionRefusedError) as caught:
        client._open()
    failed = request.node.stash[shared.FAILED_CONNECTS]
    assert failed == [shared.describe(caught.value)]
    failed *= shared.SHOWN + 2
    report = pytest.TestReport("id", ("", 0, ""), {}, outcome, None, "call")
    hook = shared.pytest_runtest_makereport(request.node)
    next(hook)
    with pytest.raises(StopIteration) as done:
        hook.send(report)
    assert done.value.value is report
    if outcome == "passed":
        assert report.sections == []
        return
    [(title, text)] = report.sections
    *lines, last = text.splitlines()
    assert title == "failed connections to an adb server"
    assert lines == failed[: shared.SHOWN]
    assert f"ConnectionRefusedError, errno {caught.value.errno}: " in lines[0]
    assert last == "and 2 more"
    assert str(port) not in text
