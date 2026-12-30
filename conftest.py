"""What every test of uicrawl shares beside the parts copied into tests/conftest.py."""

from __future__ import annotations

import os
import socket
import struct
from typing import TYPE_CHECKING

import pytest

from adbwire.adb import AdbClient

if TYPE_CHECKING:
    from collections.abc import Iterator

# On, for 0 seconds: `struct linger` holds two shorts on Windows, two ints elsewhere.
NO_LINGER = struct.pack("hh" if os.name == "nt" else "ii", 1, 0)


@pytest.fixture(autouse=True)
def _no_waiting_sockets() -> Iterator[None]:
    """Close every connection of the client with a reset: none stays in TIME_WAIT.

    The suite opens more than 300,000 connections in minutes. Closed the usual way
    they fill the system's table of waiting sockets, and a new connection then failed
    now and then (timed out, or "address in use" on Windows). The client closes only
    after it has read what it asked for.
    """
    original = AdbClient._open

    def opened(client: AdbClient, timeout: float | None = None) -> socket.socket:
        sock = original(client, timeout)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, NO_LINGER)
        return sock

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(AdbClient, "_open", opened)
        yield
