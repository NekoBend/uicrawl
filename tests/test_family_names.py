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
attribute called ``device``. ``import TOOL``, ``from TOOL import *`` and the
import of a whole module with ``from TOOL import module`` are refused, as the
names used through them would not be seen. So are an assignment that gives a
device another name, also as part of a tuple, a collection or a condition, and a
plain ``getattr(device, name)`` or ``hasattr`` whose name is no literal. Not seen:
a device that gets another name in any other way (a parameter, a loop, a ``with``,
the result of a call such as ``Device()``), and ``getattr`` called by another name.
"""

from __future__ import annotations

import ast
import importlib
from pathlib import Path
from types import ModuleType

import pytest

from uicrawl.device import Device

PACKAGE = Path(__file__).resolve().parent.parent / "src" / "uicrawl"
SOURCES = sorted(PACKAGE.rglob("*.py"))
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
# Attributes that adbwire sets on each device it makes, not on the class.
SET_WHEN_MADE = frozenset({"_starts_answered"})
# A function whose ``device`` is no device: the entries of a list in an error.
OTHER_DEVICES = ("cli/crawl_press.py", "_none_ready")


# Calls that read an attribute by its name.
_BY_NAME = frozenset({"getattr", "hasattr"})


def imported_names(source: str | bytes) -> dict[str, set[str]]:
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


def device_attributes(source: str | bytes, *, without: str | None = None) -> set[str]:
    """Return the attributes `source` reads from something called ``device``,
    outside its top-level function `without`, which must be there."""
    tree = ast.parse(source)
    if without is not None:
        kept = [n for n in tree.body if getattr(n, "name", None) != without]
        assert len(kept) == len(tree.body) - 1, f"no function {without}"
        tree.body = kept
    added = {id(n.target) for n in ast.walk(tree) if isinstance(n, ast.AugAssign)}
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and _is_device(node.value):
            if isinstance(node.ctx, ast.Load) or id(node) in added:
                found.add(node.attr)
        elif isinstance(node, ast.Call) and node.args and _is_device(node.args[0]):
            if isinstance(node.func, ast.Name) and node.func.id in _BY_NAME:
                name = node.args[1] if len(node.args) > 1 else None
                assert isinstance(name, ast.Constant), f"line {node.lineno}: no literal"
                found.add(str(name.value))
        elif isinstance(node, ast.Assign | ast.AnnAssign | ast.NamedExpr):
            to = node.targets if isinstance(node, ast.Assign) else [node.target]
            same = node.value is not None and _is_device(node.value)
            same = same and all(_is_device(t) for t in to)
            assert same or not _may_be_device(node.value), (
                f"line {node.lineno}: a device under another name is not followed"
            )
    return found


def _may_be_device(node: ast.expr | None) -> bool:
    """Whether a value is a device, holds one, or is one in some case: looked for
    in tuples, lists, sets, dicts, ``if`` expressions and ``and`` and ``or``."""
    if node is None:
        return False
    if isinstance(node, ast.Tuple | ast.List | ast.Set):
        return any(_may_be_device(e) for e in node.elts)
    if isinstance(node, ast.Dict | ast.BoolOp):
        return any(_may_be_device(v) for v in node.values)
    if isinstance(node, ast.IfExp):
        return _may_be_device(node.body) or _may_be_device(node.orelse)
    return _is_device(node)


def _is_device(node: ast.expr) -> bool:
    return (isinstance(node, ast.Name) and node.id == "device") or (
        isinstance(node, ast.Attribute) and node.attr == "device"
    )


def test_the_imported_names_are_exactly_the_listed_ones() -> None:
    used: dict[str, set[str]] = {}
    for path in SOURCES:
        for module, names in imported_names(path.read_bytes()).items():
            used.setdefault(module, set()).update(names)
    assert used == IMPORTED


@pytest.mark.parametrize("module", sorted(IMPORTED))
def test_each_imported_name_exists_and_is_no_module(module: str) -> None:
    # The names used through an imported module would not be seen.
    held = importlib.import_module(module)
    assert [name for name in sorted(IMPORTED[module]) if not hasattr(held, name)] == []
    modules = [n for n in IMPORTED[module] if isinstance(getattr(held, n), ModuleType)]
    assert modules == []


def test_the_device_attributes_are_exactly_the_listed_ones() -> None:
    used: set[str] = set()
    for path in SOURCES:
        other = path.relative_to(PACKAGE).as_posix() == OTHER_DEVICES[0]
        used |= device_attributes(
            path.read_bytes(), without=OTHER_DEVICES[1] if other else None
        )
    assert used == SET_WHEN_MADE.union(*MEMBERS.values())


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


def test_the_attributes_set_on_a_new_device_are_there(fake_adb) -> None:
    fake_adb.add_device("emulator-5554")
    # The part of the device that adbwire defines has them by itself, so they are
    # adbwire's.
    [part, *_] = [
        made
        for made in Device.__mro__
        if made.__module__.split(".")[0] == "adbwire" and "__init__" in vars(made)
    ]
    for made in (part, Device):
        device = made(adb_server=fake_adb.address)
        assert vars(device).keys() >= SET_WHEN_MADE, made


def test_the_readers_find_each_form() -> None:
    source = (
        "from uiprobe.model import Screen as S\n"
        "def f(device):\n"
        "    from adbwire.pin import A, B\n"
        "    device.tap(1, 2)\n"
        "    self.device.pin_epoch\n"
        "    other.key\n"
        "    device.mark = 1\n"
        "    device.count += 1\n"
        "    getattr(device, 'key', None)\n"
        "    self.device = device\n"
        "from .device import Own\n"
        "from json import dumps\n"
    )
    assert imported_names(source) == {
        "uiprobe.model": {"Screen"},
        "adbwire.pin": {"A", "B"},
    }
    assert device_attributes(source) == {"tap", "pin_epoch", "count", "key"}
    assert device_attributes(source, without="f") == set()


@pytest.mark.parametrize("source", ["import uiprobe.model", "from uidrive import *"])
def test_an_import_that_hides_the_names_is_refused(source: str) -> None:
    with pytest.raises(AssertionError):
        imported_names(source)


@pytest.mark.parametrize(
    "source",
    [
        "other = device",
        "other = self.device",
        "other: Device = device",
        "print(other := device)",
        "other, seconds = device, 5",
        "other = device if device is not None else another",
        "other = self.device or another",
        "held = {'one': [device]}",
        "getattr(device, name)",
    ],
)
def test_a_device_that_cannot_be_followed_is_refused(source: str) -> None:
    with pytest.raises(AssertionError):
        device_attributes(source)
