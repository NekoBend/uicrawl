# uicrawl

[![ci](https://github.com/NekoBend/uicrawl/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/NekoBend/uicrawl/actions/workflows/ci.yml) [![license](https://img.shields.io/badge/license-MIT-blue)](LICENSE) [![python](https://img.shields.io/badge/python-3.12%2B-blue)](#requirements)

uicrawl crawls the screens of an Android app. By default it previews: it shows what a crawl would press on the screen showing now, and presses nothing. With `--press` it presses for real and records every step in a run folder, which it can show as a tree of screens.

It is built on [uiprobe](https://github.com/NekoBend/uiprobe), which reads the screen, and on `uidrive` and `stateset`, which send the input and start the app.

| Command | What it does | Details |
| --- | --- | --- |
| `crawl` | Previews what a crawl would press, using the settings file; with `--press` (or `press = true` in the file), crawls for real into a run folder. | [Crawling an app](docs/crawl.md) |
| `tree` | Shows a run folder as a tree, or as one HTML page. | [Showing a crawl run as a tree](docs/commands.md#showing-a-crawl-run-as-a-tree) |
| `init` | Creates the settings file `uiprobe.toml`; needs no device. | [Creating the settings file](docs/commands.md#creating-the-settings-file) |

## Status

uicrawl is alpha software: the command line, the JSON formats, the run folder and the Python API may change in any later version. This is a development snapshot, version 0.1.0a1.dev0; no alpha is tagged yet.

The guards have been checked mostly on Android emulators, and in a few supervised runs on Samsung Galaxy phones (Android 16 and 17, including a foldable); other devices and Android versions may behave differently.

## Safety

These are the defaults of a crawl. Most of them are settings you can change in `uiprobe.toml` or with an option. None is a guarantee (see [Safety](docs/safety.md)).

- `crawl` previews and presses nothing until you give `--press` or set `press = true` in the settings file.
- A pressing crawl runs on an emulator only. A real device needs `--allow-real-device` on every run; the settings file cannot give it.
- A pressing crawl force-stops the app and then starts it, which loses what the app had not saved. `--no-restart` leaves out only this first force-stop: when the crawl restarts the app later, it force-stops it again.
- By default it does not press an element with a deny word, a confirm button on a screen where a deny word appears anywhere, a dialog's positive button, or any element of a screen that says it cannot be undone.
- By default it does not press switches, checkboxes, radio buttons, sliders, or elements with no label. Password fields, and text fields that the device reports as editable or that have a known class name, are never pressed, and the crawl never types; no setting changes that. A custom control with none of these signs can be pressed (see [what a crawl presses](docs/scope.md#what-a-crawl-presses-and-what-it-never-presses)).
- By default it presses only in the app you name; `also_target` in the settings file adds packages. A tap goes out only when the window at its point belongs to the app, checked at the last read before the tap.
- It scrolls lists only when you ask (`--scroll`). The settings file that `uicrawl init` writes stops a run after 300 actions or 30 minutes; a slow read can run past the time.

Use an emulator, or a test device with test accounts. Do not run a crawl on a phone that holds your own accounts, payment methods or messages. Automating an app you do not own may break its terms of service. A run folder holds the texts of the screens, which may include personal data: look at it before you share it.

## Requirements

- Python 3.12 or newer.
- `adb` from the Android SDK Platform-Tools, and a device or emulator that adb can see. `init` and `tree` need neither.
- No Python packages but `uiprobe`, `adbwire` and what they depend on; pip and uv fetch them from GitHub, so `git` has to be installed.

CI tests uicrawl on Linux and Windows with Python 3.12, 3.13 and 3.14. macOS is not tested in CI yet.

## Installation

From the GitHub repository:

```sh
pip install git+https://github.com/NekoBend/uicrawl.git
```

or, to install the command `uicrawl` in its own environment:

```sh
uv tool install git+https://github.com/NekoBend/uicrawl.git
```

With pip, the commands `uiprobe`, `uidrive` and `stateset` come along. `uv tool install` offers only `uicrawl`; for `uiprobe devices` and `uiprobe diagnose` install uiprobe in the same way.

Earlier snapshots of uiprobe held uicrawl themselves. Do not install one of those beside this distribution: both claim the same files.

## Quick start

```sh
uicrawl init                                            # writes uiprobe.toml
uicrawl crawl com.example.app --dry-run                 # previews the screen showing now
uicrawl crawl com.example.app --press --out run1        # presses, on an emulator
uicrawl tree run1                                       # shows the run
```

From Python, `uicrawl.preview()` gives the preview and `uicrawl.crawl_run()` runs a pressing crawl: see [Python](docs/python.md).

## Network and privacy

uicrawl connects only to the adb server, through uiprobe: `127.0.0.1:5037` unless you choose another address. It makes no other network connection and no DNS lookup. Details: [Network and privacy](docs/network.md).

## Documentation

- [Crawling an app](docs/crawl.md): the preview and the pressing crawl, with the reasons, deny words and limits.
- [Commands](docs/commands.md): `tree`, `init`, and when a crawl needs a person.
- [Settings file](docs/settings.md): `uiprobe.toml`.
- [The run folder](docs/run-folder.md): the files that a run writes.
- [Python](docs/python.md): the Python API.
- [Output formats](docs/output.md): the JSON documents and the stop reasons.
- [What a crawl does and does not do](docs/scope.md): a map in short form.
- [Network and privacy](docs/network.md): what the notifications start and send.
- [Safety](docs/safety.md): what a crawl sends, what the guards cannot see, and known limits.
- In uiprobe: the [options](https://github.com/NekoBend/uiprobe/blob/main/docs/commands.md#options) and [environment variables](https://github.com/NekoBend/uiprobe/blob/main/docs/commands.md#environment-variables) that every tool shares, and the [exit codes](https://github.com/NekoBend/uiprobe/blob/main/docs/output.md#exit-codes).

## Development

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv run pytest
```

The tests need no device and no adb: they talk to a fake adb server on a loopback port, and guards fail a test that, while it runs, reaches another address, starts a program it does not expect, deletes or renames a file outside its own temporary folder, or opens a file of this repository for writing (tool caches apart). They do not see a file outside the repository that a test opens for writing. `tests/adbwire/`, `tests/conftest.py` and `tests/fake_device.py` are copies; the first line of each names the repository and the commit it comes from.

The older commits of `src/uicrawl`, `tests` and `docs` come from the uiprobe repository, where uicrawl began.

## Contributing

Issues are welcome. Report a suspected vulnerability privately instead, as [SECURITY.md](SECURITY.md) describes. While uicrawl is alpha, pull requests are not accepted yet.

## License

MIT. See [LICENSE](LICENSE).
