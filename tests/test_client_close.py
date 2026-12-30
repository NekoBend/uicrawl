"""How the connections of the tests close (see conftest.py at the top)."""

from __future__ import annotations

import socket
import struct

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
        stream.send(b"last\n")
    fake_adb.stop()  # waits for the handler
    assert got[0] is not None
    assert got[0].strip() == b"last"
    assert not got[1]  # the end of the input, not a reset
