# uicrawl

[![ci](https://github.com/NekoBend/uicrawl/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/NekoBend/uicrawl/actions/workflows/ci.yml) [![license](https://img.shields.io/badge/license-MIT-blue)](LICENSE) [![python](https://img.shields.io/badge/python-3.12%2B-blue)](#requirements)

Crawl the screens of an Android app, and see the run as a tree.

Preview what a crawl would press on the screen showing now:

```sh
uicrawl init                               # write the settings file
uicrawl crawl com.example.app --dry-run    # press nothing
```

- **Previews first:** without `--press` (or `press = true` in the settings file)
  it only says what it would press on the screen showing now.
- **Holds back:** by default it skips labels such as "Delete" or "Buy", switches,
  sliders, elements with no label and more ([the rules](docs/scope.md)).
- **Keeps a record:** a pressing run writes its steps and screens into a new folder.

**Status: alpha,** a development snapshot. The commands, the JSON, the files and the
Python API may change in any version. No version is tagged yet.

## Installation

uicrawl is not on PyPI. Install it from GitHub (git is needed):

```sh
pip install git+https://github.com/NekoBend/uicrawl.git
```

- This also brings the commands `uiprobe`, `uidrive` and `stateset`.
- For an environment of its own, write `uv tool install` in place of `pip install`.
  It offers `uicrawl` alone; install uiprobe the same way for `uiprobe devices`
  and `uiprobe diagnose`.
- **With an older uicrawl, uiprobe or uidrive, uninstall first:** older versions hold
  files of the other tools, under the same version number.

  ```sh
  pip uninstall uicrawl uidrive uiprobe stateset adbwire adbguest
  ```

  With uv: `uv tool uninstall uicrawl`, and the same for `uidrive` and `uiprobe`.
  Then install again what you use.

## What it can do

| You want to | Use | More |
| --- | --- | --- |
| see what a crawl would press | `uicrawl crawl PACKAGE --dry-run` | [crawl.md](docs/crawl.md) |
| crawl an app | `uicrawl crawl PACKAGE --press --out DIR` | [crawl.md](docs/crawl.md#pressing-crawl---press) |
| see a run as a tree, or as one HTML page | `uicrawl tree DIR`, `--html OUT.html` | [commands.md](docs/commands.md#showing-a-crawl-run-as-a-tree) |
| choose words, rules and limits | `uiprobe.toml`, written by `uicrawl init` | [settings.md](docs/settings.md) |
| also reach rows below the fold | `--scroll` | [safety.md](docs/safety.md#a-wheel-scroll-from-the-crawl) |
| press in more apps than one | `also_target` in the settings file | [safety.md](docs/safety.md#listing-more-apps-also_target) |
| keep screen texts out of the run folder | `--no-record-text` | [run-folder.md](docs/run-folder.md#what-is-recorded-of-a-screens-texts) |
| be told when a run stopped and needs you | `--notify-device`, `--notify-desktop` | [commands.md](docs/commands.md#when-a-crawl-needs-a-person) |
| do it from Python | `uicrawl.preview()`, `uicrawl.crawl_run()` | [python.md](docs/python.md) |

## Example

On a test emulator, crawl the app and show the run. **This force-stops the app, which
loses what it had not saved.** Read [Good to know](#good-to-know) first.

```sh
uicrawl crawl com.example.app --press --out run1
uicrawl tree run1
```

A part of such a tree, of the Settings app, shortened:

```text
com.android.settings (com.android.settings)
├─ Search Settings ·
├─ Network & internet
│  ├─ Internet
│  │  ├─ Add network ·
│  │  └─ T-Mobile ·
│  └─ Airplane mode [no change]
```

`·` means no confirmed press: a tap that was cut off may still have reached the
device. `[no change]` means that the same screen stayed.

## Good to know

- **Use an emulator, or a test device with test accounts.** Never a phone with your
  own accounts, payment methods or messages ([why](docs/safety.md#real-devices-and-test-accounts)).
- **Pressing on a real device needs `--allow-real-device`** on every run. The
  settings file cannot give it.
- **`press = true` in the settings file makes `uicrawl crawl` press,** once it has a
  folder for the run (`--out` or `runs_dir`). With `--dry-run` it never presses;
  leave out `--out` then.
- **A pressing run force-stops the app,** at the start and at later restarts. What
  the app had not saved is lost. `--no-restart` leaves out only the first stop.
- **The rules are no guarantee.** They read texts, ids and structure, not pixels, so
  they cannot tell what an icon shows ([limits](docs/safety.md#what-the-guards-cannot-see)).
- **It never types.** It does not press password fields and the text fields it
  recognises; a custom field can escape it ([which ones](docs/scope.md#what-a-crawl-presses-and-what-it-never-presses)).
- **By default it presses only in the app you name,** and checks the window under
  each tap just before it.
- **`init` sets limits of 300 actions and 30 minutes.** A read in progress can
  finish later.
- **By default a run folder holds the texts of the screens,** which can be personal. Look at it
  before you share it ([what is recorded](docs/safety.md#texts-in-run-folders)).
- **It connects only to the adb server,** by default on this computer
  ([network](docs/network.md)).
- **Automating an app you do not own** may break its terms of service.
- **Tried mostly on emulators,** and in a few supervised runs on Samsung Galaxy
  phones with Android 16 and 17. Other devices may behave differently.

## Requirements

- Python 3.12 or later. CI covers Linux and Windows, but not macOS.
- To crawl: `adb` from the Android SDK Platform-Tools, and a device or emulator that
  adb can see.
- `init` and `tree` need neither.

uicrawl needs four packages, and what they need. The installation brings them from
GitHub:

- [uiprobe](https://github.com/NekoBend/uiprobe) reads the screen.
- [uidrive](https://github.com/NekoBend/uidrive) sends the input.
- [stateset](https://github.com/NekoBend/stateset) starts and stops the app.
- [adbwire](https://github.com/NekoBend/adbwire) speaks to the adb server.

## Documentation

| Page | About |
| --- | --- |
| [crawl.md](docs/crawl.md) | the preview and the pressing crawl: options, rules, reasons |
| [scope.md](docs/scope.md) | what a crawl does and does not do, in short |
| [safety.md](docs/safety.md) | what is sent, what the rules cannot see, known limits |
| [settings.md](docs/settings.md) | the settings file `uiprobe.toml` |
| [commands.md](docs/commands.md) | `tree`, `init`, and when a crawl needs a person |
| [run-folder.md](docs/run-folder.md) | the files that a run writes |
| [output.md](docs/output.md) | JSON documents and stop reasons |
| [python.md](docs/python.md) | the Python API |
| [network.md](docs/network.md) | connections and notifications |
| [development.md](docs/development.md) | checks, tests and their guards |
| [CHANGELOG.md](CHANGELOG.md) | what changed |

Shared by all the tools, in uiprobe:
[options](https://github.com/NekoBend/uiprobe/blob/main/docs/commands.md#options),
[environment variables](https://github.com/NekoBend/uiprobe/blob/main/docs/commands.md#environment-variables),
[exit codes](https://github.com/NekoBend/uiprobe/blob/main/docs/output.md#exit-codes).

## Questions and contributions

- Bugs and questions: [GitHub issues](https://github.com/NekoBend/uicrawl/issues)
- Security problems: privately, see [SECURITY.md](SECURITY.md)
- Pull requests are not accepted while uicrawl is in alpha.

## Development

With [uv](https://docs.astral.sh/uv/), from the repository root. No device and no
adb are needed ([more](docs/development.md)).

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv run pytest
```

## License

MIT. See [LICENSE](LICENSE).
