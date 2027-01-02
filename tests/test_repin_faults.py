"""Fail every request of a short crawl once, in turn, and check the pin rule.

The rule: after a request on the pinned device failed, no input, force-stop
or app start goes out until the identity was read again, successfully,
through the number that input goes to; once the pin failed, nothing goes
out at all. Each run fails exactly one adb client call (the N-th) with one
kind of error, for every N of the run without faults and every kind. The
kind ``reply_lost`` lets the request reach the server and then fails it.

In the swapped variant the device turns into another one (another boot id)
at the moment of the failure: then no input may go out after it at all, so
an input sent on a decision or a proof from before the failure is caught
too.
"""

from __future__ import annotations

import functools
import os
import traceback
from typing import TYPE_CHECKING

import pytest

from adbwire.adb import AdbClient
from adbwire.select import IDENTITY_COMMAND
from tests.adbwire.fake_adb_server import FakeAdbServer
from tests.fake_device import FakeAndroid
from uicrawl import Device
from uicrawl.crawl import Limits
from uicrawl.guards import words
from uiprobe.errors import (
    AdbError,
    AdbServerUnavailableError,
    DeviceNotFoundError,
    DeviceOfflineError,
    UiprobeError,
)

from .crawl_driver.helpers import SCREENS, SERIAL, TRANSPORT, Clock, run

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

KINDS: dict[str, Callable[[], Exception]] = {
    "offline": lambda: DeviceOfflineError("device offline", details={}),
    "not_found": lambda: DeviceNotFoundError(
        f"device {SERIAL!r} not found", details={"serial": SERIAL}
    ),
    "server_gone": lambda: AdbServerUnavailableError(
        "adb server is unavailable", details={}
    ),
    "broken": lambda: AdbError("connection closed", details={}),
    "reply_lost": lambda: AdbError("connection closed", details={}),
    # Not an adb error at all (an address family that went away, say): the
    # rule must not depend on the kind of error.
    "other": lambda: ValueError("address family not supported"),
}
CHANGING = ("input ", "monkey ", "am ")
LIMITS = Limits(actions=4)
OTHER_BOOT = "0f1e2d3c-4b5a-4968-8778-695a4b3c2d1e"


class Faults:
    """Counts adb client calls, fails the `fail_at`-th, logs every call."""

    def __init__(self, fail_at: int | None, kind: str, *, swap: bool = False) -> None:
        self.swap = swap
        self.android: FakeAndroid | None = None
        self.calls = 0
        self.fail_at = fail_at
        self.kind = kind
        self.failed_at: int | None = None  # index in `log`
        # (outcome, method, command, transport id, the pin had failed)
        self.log: list[tuple[str, str, str | None, int | None, bool]] = []
        self.device: Device | None = None
        # Errors that this class did not make, with the call that raised each, and
        # what ended the run.
        self.unplanned: list[tuple[str, Exception]] = []
        self.ended: Exception | str | None = None

    def story(self) -> str:
        """How the run ended, and each error that was not the planned one."""
        errors = [*self.unplanned]
        ended = self.ended
        if isinstance(ended, Exception) and all(e is not ended for _, e in errors):
            errors.append(("the end of the run", ended))
        shown = "".join(
            f"\n{where}:\n{''.join(traceback.format_exception(error))}"
            # The client puts the reason of a failed connection in here only.
            f"details: {getattr(error, 'details', None)}"
            for where, error in errors
        )
        plan = "no call" if self.fail_at is None else f"call {self.fail_at}"
        return (
            f"{plan} was to fail, the run made {self.calls} calls "
            f"and ended with {ended!r}{shown or '; no error was seen'}"
        )

    def wrap(self, name: str, original: Callable[..., object]) -> Callable[..., object]:
        def real(client: AdbClient, *args: object, **kwargs: object) -> object:
            try:
                return original(client, *args, **kwargs)
            except Exception as error:
                what = f"{name} {args[1]!r}" if name != "devices" else name
                self.unplanned.append((f"call {self.calls}, {what}", error))
                raise

        def call(client: AdbClient, *args: object, **kwargs: object) -> object:
            self.calls += 1
            command = str(args[1]) if name in ("shell", "exec_out") else None
            transport = kwargs.get("transport_id")
            number = transport if isinstance(transport, int) else None
            broken = getattr(self.device, "_broken", None) is not None
            if self.calls == self.fail_at:
                if self.kind == "reply_lost":
                    real(client, *args, **kwargs)  # it reached the server
                if self.swap and self.android is not None:
                    self.android.boot_id = OTHER_BOOT
                self.failed_at = len(self.log)
                self.log.append(("failed", name, command, number, broken))
                error = KINDS[self.kind]()
                raise error
            result = real(client, *args, **kwargs)
            self.log.append(("ok", name, command, number, broken))
            return result

        return call


@pytest.fixture(autouse=True)
def _cheap_pure_work(monkeypatch: pytest.MonkeyPatch) -> None:
    """Save time on work that decides nothing in this file.

    The test runs about 100 crawls per case. The per-character class of the
    label guard is a pure function, so a cache returns the same answers, and
    the run files are not read back after a power loss, so their fsync is
    skipped (the data is still written).
    """
    cached = functools.lru_cache(maxsize=None)(words._is_invisible)
    monkeypatch.setattr(words, "_is_invisible", cached)
    monkeypatch.setattr(os, "fsync", lambda _fd: None)


def crawl_with(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, faults: Faults, name: str
) -> None:
    with FakeAdbServer() as server, monkeypatch.context() as patch:
        faults.android = FakeAndroid(
            server, SERIAL, SCREENS, start="home", transport_id=TRANSPORT
        )
        for method in ("devices", "shell", "exec_out"):
            patch.setattr(
                AdbClient, method, faults.wrap(method, getattr(AdbClient, method))
            )
        try:
            device = Device(adb_server=server.address, pin=True)
        except (UiprobeError, ValueError) as error:
            faults.ended = error
            return  # the fault hit the choice or the first pin: nothing else
        faults.device = device
        ticks = [0.0]

        def clock() -> float:
            ticks[0] += 0.25
            return ticks[0]

        device._clock = clock  # the test seam of Device: no real waiting
        device._sleep = lambda _seconds: None
        # An ending with an error is allowed; what went out is checked.
        try:
            result = run(device, Clock(), tmp_path / name, limits=LIMITS)
            faults.ended = result.stop_reason
        except (UiprobeError, ValueError) as error:
            faults.ended = error


def violations(faults: Faults) -> list[str]:
    """Inputs that went out after the fault without a fresh proof, and
    anything that went out after the pin failed."""
    found: list[str] = []
    start = faults.failed_at
    log = faults.log
    for index, (outcome, name, command, number, broken) in enumerate(log):
        if outcome != "ok":
            continue
        if broken:
            found.append(f"#{index} {name} {command!r} after the pin failed")
        if start is None or index < start or name != "shell" or command is None:
            continue
        if not command.startswith(CHANGING):
            continue
        if faults.swap:
            found.append(f"#{index} {command!r} on {number} to a swapped device")
            continue
        proven = any(
            log[j][0] == "ok"
            and log[j][1] == "shell"
            and log[j][2] == IDENTITY_COMMAND
            and log[j][3] == number
            for j in range(start + 1, index)
        )
        if not proven:
            found.append(f"#{index} {command!r} on {number} without a new proof")
    return found


def test_the_crawl_without_faults_sends_inputs(tmp_path, monkeypatch):
    faults = Faults(None, "offline")
    crawl_with(tmp_path, monkeypatch, faults, "clean")
    inputs = [e[2] for e in faults.log if e[2] and e[2].startswith(CHANGING)]
    # a launch, taps and a BACK: the faults have every kind of input to hit
    story = faults.story()
    assert any(c.startswith("am start ") for c in inputs), story
    # a tap held 10 ms
    assert any(c.startswith("input swipe ") for c in inputs), story
    assert any("KEYCODE_BACK" in c for c in inputs), story
    assert violations(faults) == [], story
    assert story.startswith("no call was to fail, the run made ")


@pytest.mark.parametrize(
    ("method", "after", "ended"),
    [
        ("devices", "", "AdbServerUnavailableError"),  # before the device is made
        ("shell", "dumpsys input_method", "AdbServerUnavailableError"),
        ("shell", "wm size", "max_actions"),  # the crawl handles it and goes on
    ],
)
def test_an_error_that_no_fault_made_is_in_the_message(
    tmp_path, monkeypatch, method, after, ended
):
    """Such as a connection that timed out, also when the crawl handled it. The
    first call of `method` after the command `after` fails."""
    faults = Faults(1000, "broken")
    original = getattr(AdbClient, method)
    failed: list[str] = []

    def fails_once(client, *args, **kwargs):
        if not failed and (not after or any(e[2] == after for e in faults.log)):
            what = f"{method} {args[1]!r}" if method == "shell" else method
            failed.append(f"call {faults.calls}, {what}:")
            raise AdbServerUnavailableError("no server", details={"reason": "10060"})
        return original(client, *args, **kwargs)

    monkeypatch.setattr(AdbClient, method, fails_once)
    crawl_with(tmp_path, monkeypatch, faults, "early")
    story = faults.story()
    assert "call 1000 was to fail" in story
    assert f"ended with {ended}" in story.replace("'", "")
    assert f"\n{failed[0]}\n" in story
    assert "AdbServerUnavailableError: no server" in story
    assert "details: {'reason': '10060'}" in story


@pytest.mark.parametrize("swap", [False, True], ids=["same", "swapped"])
@pytest.mark.parametrize("kind", sorted(KINDS))
def test_every_request_failed_once_keeps_the_pin_rule(
    tmp_path, monkeypatch, kind, swap
):
    clean = Faults(None, kind)
    crawl_with(tmp_path, monkeypatch, clean, f"clean-{kind}")
    total = clean.calls
    assert total > 50, clean.story()
    broken_runs: dict[int, list[str]] = {}
    for fail_at in range(1, total + 1):
        faults = Faults(fail_at, kind, swap=swap)
        crawl_with(tmp_path, monkeypatch, faults, f"{kind}-{swap}-{fail_at}")
        assert faults.failed_at is not None, faults.story()
        found = violations(faults)
        if found:
            broken_runs[fail_at] = found
    assert broken_runs == {}, f"{kind}: {len(broken_runs)} of {total} positions"
