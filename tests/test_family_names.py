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
names used through them would not be seen.

So that its attributes can be seen, a device keeps the name ``device``. Besides
``device.name``, it may only be an argument of a call, be compared, be indexed
(``device[key]``, not as the key), be returned directly or as a direct element of
the returned tuple, or be assigned as it is, in a statement of its own, to
``device`` or to an attribute ``device``. Every other use is refused, also a
harmless one: write it with a name ``device``. So is ``(device := ...)``, whatever
is given to the name. ``getattr(device, "name")`` and ``hasattr``, also written with
``builtins.`` before them, count as the attribute, and need a literal name.

Not seen are: what a called function does with its argument; what is read from the
result of a call or from an item, as in ``getattr(session, "device", device).tap``
or ``device[0].tap`` (it is seen after ``device = getattr(...)`` as ``device.tap``);
and ``getattr`` or ``hasattr`` under another name. The function in `OTHER_DEVICES`
is left out, as its ``device`` is an entry of a list in an error and no device.
"""

from __future__ import annotations

import ast
import importlib
from pathlib import Path
from types import ModuleType
from typing import TypeGuard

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
    above = {id(c): n for n in ast.walk(tree) for c in ast.iter_child_nodes(n)}
    found: set[str] = set()
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Name | ast.Attribute) and _is_device(node)):
            continue
        assert not isinstance(above[id(node)], ast.NamedExpr), (
            f"line {node.lineno}: this use of a device is not followed"
        )
        if not isinstance(node.ctx, ast.Load):
            continue  # a value is given to a name ``device``
        user = above[id(node)]
        if isinstance(user, ast.Attribute):
            plain_write = isinstance(user.ctx, ast.Store) and not isinstance(
                above[id(user)], ast.AugAssign
            )
            if not plain_write:
                found.add(user.attr)
        elif _reads_by_name(user, node):
            name = user.args[1] if len(user.args) > 1 else None
            assert isinstance(name, ast.Constant), f"line {node.lineno}: no literal"
            found.add(str(name.value))
        else:
            assert _is_allowed(node, user, above), (
                f"line {node.lineno}: this use of a device is not followed"
            )
    return found


def _reads_by_name(user: ast.AST, device: ast.expr) -> TypeGuard[ast.Call]:
    """Whether `user` is a ``getattr`` or ``hasattr`` that reads from `device`."""
    if not (isinstance(user, ast.Call) and user.args and user.args[0] is device):
        return False
    called = user.func
    if isinstance(called, ast.Attribute):
        of_builtins = isinstance(called.value, ast.Name) and (
            called.value.id == "builtins"
        )
        return of_builtins and called.attr in _BY_NAME
    return isinstance(called, ast.Name) and called.id in _BY_NAME


def _is_allowed(device: ast.expr, user: ast.AST, above: dict[int, ast.AST]) -> bool:
    """Whether `device` may stand where it does, directly in `user` (see the module
    docstring)."""
    match user:
        case ast.Assign():
            return all(_is_device(target) for target in user.targets)
        case ast.AnnAssign():
            return _is_device(user.target)
        case ast.Tuple():
            return isinstance(above[id(user)], ast.Return)
        case ast.Call():
            return user.func is not device
        case ast.Subscript():
            return user.value is device
        case _:
            return isinstance(user, ast.keyword | ast.Compare | ast.Return)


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
        "    builtins.hasattr(device, 'dump')\n"
        "    getattr(settings, 'serial', device)\n"
        "    getattr(settings, name, device)\n"
        "    device[0]\n"
        "    self.device = device\n"
        "    check(device, other=device)\n"
        "    device = getattr(session, 'device', device)\n"
        "    return device, device is None\n"
        "from .device import Own\n"
        "from json import dumps\n"
    )
    assert imported_names(source) == {
        "uiprobe.model": {"Screen"},
        "adbwire.pin": {"A", "B"},
    }
    assert device_attributes(source) == {"tap", "pin_epoch", "count", "key", "dump"}
    assert device_attributes(source, without="f") == set()


@pytest.mark.parametrize("made", ["getattr(session, 'device', device)", "device[0]"])
def test_what_is_made_from_a_device_is_seen_once_it_is_named_device(made: str) -> None:
    assert device_attributes(f"{made}.tap") == set()
    assert device_attributes(f"device = {made}\ndevice.tap") == {"tap"}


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
        "print((device := make()).tap)",
        "print(device := session.device)",
        "other, seconds = device, 5",
        "other = device if device is not None else another",
        "device = device or another",
        "held = [device]",
        "held = {device: 1}",
        "held[device] = 1",
        "device()",
        "device, seconds = device, 5",
        "held += [device]",
        "for other in (device,): pass",
        "with device as other: pass",
        "def f(device): return (device, 1), None",
    ],
)
def test_a_use_of_a_device_that_is_not_followed_is_refused(source: str) -> None:
    with pytest.raises(AssertionError, match="this use of a device is not followed"):
        device_attributes(source)


@pytest.mark.parametrize(
    "call",
    [
        "getattr(device, name)",
        "hasattr(device, name)",
        "builtins.getattr(device, name)",
    ],
)
def test_an_attribute_without_a_literal_name_is_refused(call: str) -> None:
    with pytest.raises(AssertionError, match="no literal"):
        device_attributes(call)
