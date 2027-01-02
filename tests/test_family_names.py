"""The names that uicrawl uses from the other tools of the family.

`IMPORTED` lists every name that the source imports from another tool, by the
module it is imported from, and `MEMBERS` every attribute that the source reads
from its device, by the tool that defines it (`SET_WHEN_MADE` has those that
exist only on a device that was made). The lists must be exactly what
the source uses, and each name must exist in the tools that are installed. So a
new use of another tool is a line here, and a tool that moves, renames or drops
a name fails here with that name.

The source is read with ast: each ``from TOOL.module import name``, also inside
a function or for type checking only, and each attribute of a variable or an
attribute called ``device``. ``import TOOL`` and ``from TOOL import *`` are
refused, as the names used through them would not be seen. Not seen: a device
under another name, and a name inside a string.
"""

from __future__ import annotations

import ast
import dis
import importlib
from pathlib import Path

import pytest

from uicrawl.device import Device

SOURCES = sorted(
    (Path(__file__).resolve().parent.parent / "src" / "uicrawl").rglob("*.py")
)
TOOLS = frozenset({"adbguest", "adbwire", "stateset", "uidrive", "uiprobe"})

IMPORTED: dict[str, frozenset[str]] = {
    "adbwire._json": frozenset({"dumps"}),
    "adbwire.errors": frozenset({"InputFailedError"}),
    "adbwire.packagename": frozenset(
        {"MAX_PACKAGE_LENGTH", "PACKAGE_PATTERN", "check_package"}
    ),
    "adbwire.pin": frozenset({"PIN_WAIT_STOPPED", "SEND_STOPPED", "_monotonic"}),
    "adbwire.select": frozenset({"PIN_NOT_PROVEN"}),
    "stateset.device": frozenset({"Device"}),
    "stateset.vibrate": frozenset({"DEFAULT_VIBRATE_MS"}),
    "uidrive.configpath": frozenset(
        {"_check_config_path", "_hint_path", "_is_missing"}
    ),
    "uidrive.device": frozenset({"Device"}),
    "uidrive.keyrules": frozenset(
        {
            "KEYS_TABLE_KEYS",
            "REFUSE_KEYS",
            "REFUSE_PREFIXES",
            "key_identity",
            "removal_warnings",
            "with_fixed_keys",
        }
    ),
    "uidrive.keys": frozenset({"FIXED_DEVICE_KEYS"}),
    "uidrive.settingsfile": frozenset(
        {
            "DEFAULTS_VERSION",
            "FORMAT_VERSION",
            "MAX_SETTINGS_BYTES",
            "SETTINGS_FILE",
            "SettingsError",
            "_Reader",
            "_capped",
            "_folder_form_base",
            "_read_bytes",
            "_shown",
            "_value_text",
            "_without_trailing_separators",
            "merge_versioned",
            "read_toml",
        }
    ),
    "uiprobe._clishared": frozenset(
        {
            "INTERRUPTED",
            "_GuidedUsageError",
            "_Parser",
            "_Program",
            "_UsageError",
            "_add_common_options",
            "_emit",
            "_fail",
            "_flush",
            "_main",
            "_new_parser",
            "_printable",
            "_run",
            "_single_serial",
            "_warn",
        }
    ),
    "uiprobe.device": frozenset({"Device"}),
    "uiprobe.device.focus": frozenset(
        {"FocusedWindow", "displays_seen", "forget_displays"}
    ),
    "uiprobe.device.reads": frozenset({"_NoDumpError"}),
    "uiprobe.device.screen": frozenset({"HOME_COMMAND"}),
    "uiprobe.errors": frozenset(
        {
            "AdbError",
            "AdbServerUnavailableError",
            "DeviceNotFoundError",
            "DeviceOfflineError",
            "DeviceUnauthorizedError",
            "DumpError",
            "ElementNotFoundError",
            "ElementNotVisibleError",
            "LaunchFailedError",
            "MultipleDevicesError",
            "MultipleElementsError",
            "ScreenshotFailedError",
            "UiprobeError",
        }
    ),
    "uiprobe.inputwindows": frozenset(
        {
            "InputWindow",
            "ROTATION",
            "Unreadable",
            "_CO_VARKEYWORDS",
            "_FIRST_APP_UID",
            "_TAKES_NAMED",
            "_app_named",
            "_app_window",
            "_takes_named",
        }
    ),
    "uiprobe.model": frozenset(
        {"Bounds", "Element", "MIN_VISIBLE_PX", "Screen", "_name", "_quote"}
    ),
    "uiprobe.packageuid": frozenset({"PackageUid"}),
    "uiprobe.pngfile": frozenset(
        {"PngInterruptedError", "check_new_path", "depends_on_a_drive_folder"}
    ),
}

# The attributes read from the device, by the tool whose class defines them.
MEMBERS: dict[str, frozenset[str]] = {
    "adbwire": frozenset(
        {
            "can_repin",
            "pin_epoch",
            "pin_transport",
            "pin_watch",
            "pinned_identity",
            "repins",
            "serial",
            "set_pin_watch",
        }
    ),
    "stateset": frozenset(
        {
            "_launch_component",
            "_start_component",
            "stop_app",
            "vibrate",
        }
    ),
    "uidrive": frozenset({"_wheel_scroll", "_wheel_supported", "key", "tap"}),
    "uiprobe": frozenset(
        {
            "check_pin",
            "dump",
            "focused_window",
            "foreground",
            "home_package",
            "is_emulator",
            "keyboard_shown",
            "package_uid",
            "screenshot",
            "window_at",
        }
    ),
}
# Attributes that a tool's ``__init__`` sets on the device, by that tool.
SET_WHEN_MADE: dict[str, frozenset[str]] = {
    "adbwire": frozenset({"_starts_answered"}),
}
# Attributes of a ``device`` that is no device: the JSON object of a run's plan.
OTHER_DEVICE = frozenset({"get"})


def imported_names(source: str) -> dict[str, set[str]]:
    """Return the names `source` imports from the other tools, by module."""
    found: dict[str, set[str]] = {}
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            whole = [a.name for a in node.names if a.name.split(".")[0] in TOOLS]
            assert not whole, f"line {node.lineno}: import names from {whole} instead"
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            if node.module.split(".")[0] not in TOOLS:
                continue
            names = {alias.name for alias in node.names}
            assert "*" not in names, f"line {node.lineno}: import * hides the names"
            found.setdefault(node.module, set()).update(names)
    return found


def device_attributes(source: str) -> set[str]:
    """Return the attributes `source` reads from something called ``device``."""
    return {
        node.attr
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Attribute)
        and (
            (isinstance(node.value, ast.Name) and node.value.id == "device")
            or (isinstance(node.value, ast.Attribute) and node.value.attr == "device")
        )
    }


def test_the_imported_names_are_exactly_the_listed_ones() -> None:
    used: dict[str, set[str]] = {}
    for path in SOURCES:
        for module, names in imported_names(path.read_text(encoding="utf-8")).items():
            used.setdefault(module, set()).update(names)
    assert used == IMPORTED


@pytest.mark.parametrize("module", sorted(IMPORTED))
def test_each_imported_name_exists(module: str) -> None:
    held = vars(importlib.import_module(module))
    assert sorted(IMPORTED[module] - held.keys()) == []


def test_the_device_attributes_are_exactly_the_listed_ones() -> None:
    used: set[str] = set()
    for path in SOURCES:
        used |= device_attributes(path.read_text(encoding="utf-8"))
    assert used - OTHER_DEVICE == frozenset().union(
        *MEMBERS.values(), *SET_WHEN_MADE.values()
    )


@pytest.mark.parametrize("tool", sorted(MEMBERS))
def test_each_device_attribute_is_defined_by_its_tool(tool: str) -> None:
    homes = {
        name: next(
            (c.__module__.split(".")[0] for c in Device.__mro__ if name in vars(c)),
            None,
        )
        for name in MEMBERS[tool]
    }
    assert homes == dict.fromkeys(homes, tool)


@pytest.mark.parametrize("tool", sorted(SET_WHEN_MADE))
def test_each_attribute_set_on_a_new_device_is_set_by_its_tool(tool: str) -> None:
    # Read from the code of each ``__init__``: a device made here would look for
    # the adb server.
    stored = {
        step.argval
        for made in Device.__mro__
        if made.__module__.split(".")[0] == tool and "__init__" in vars(made)
        for step in dis.get_instructions(vars(made)["__init__"])
        if step.opname == "STORE_ATTR"
    }
    assert sorted(SET_WHEN_MADE[tool] - stored) == []


def test_the_readers_find_each_form() -> None:
    source = (
        "from uiprobe.model import Screen as S\n"
        "def f(device):\n"
        "    from adbwire.pin import A, B\n"
        "    device.tap(1, 2)\n"
        "    self.device.pin_epoch\n"
        "    other.key\n"
        "from .device import Own\n"
        "from json import dumps\n"
    )
    assert imported_names(source) == {
        "uiprobe.model": {"Screen"},
        "adbwire.pin": {"A", "B"},
    }
    assert device_attributes(source) == {"tap", "pin_epoch"}


@pytest.mark.parametrize("source", ["import uiprobe.model", "from uidrive import *"])
def test_an_import_that_hides_the_names_is_refused(source: str) -> None:
    with pytest.raises(AssertionError):
        imported_names(source)
