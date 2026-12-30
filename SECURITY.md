# Security policy

## Reporting a vulnerability

Report a suspected vulnerability privately through GitHub: on the repository's **Security** tab, choose **Report a vulnerability**. This is the only channel for reports; there is no email address. Please do not open a public issue for a vulnerability. When you are not sure whether something is a security problem, report it privately anyway.

Please include the uicrawl commit you ran (the version number does not identify a snapshot), your operating system and Python version, your Platform-Tools version (`adb version`) and the Android version or API level of the device.

A run folder and a dump can hold any text that was on the screen, which may include personal data. Leave such data out of a report, or replace it with made-up text.

## Supported versions

uicrawl is alpha software, and no version is tagged yet. Only the latest commit on the `main` branch is supported.

## What counts as a vulnerability

Any way to make uicrawl break a safety, network or privacy rule that its documentation states is a vulnerability. For example:

- The crawl preview sends input or an app launch to the device, or creates a file or folder on this computer ([previewing a crawl](docs/crawl.md)).
- A pressing crawl presses on a device that is not an emulator without `--allow-real-device`, or takes that permission from the settings file ([pressing crawl](docs/crawl.md#pressing-crawl---press)).
- A pressing crawl types text, or presses a password field or a text field that it recognises ([which ones](docs/scope.md#what-a-crawl-presses-and-what-it-never-presses)).
- A password field's text is written to a run folder ([texts in run folders](docs/safety.md#texts-in-run-folders)). A screenshot holds pixels and is not covered by this.
- uicrawl changes, replaces or deletes a file that existed before it ran.
- uicrawl connects to an address other than the adb server, or makes a DNS lookup ([network and privacy](docs/network.md)).
- A pressing crawl sends a vibration without `--notify-device` or `[notify] device = true`, sends more than one, sends one for a stop reason other than `keyboard_stuck`, `relaunch_limit`, `dump_failed_repeatedly` or `not_sent`, sends it to a device other than the run's own (one whose identity was not read again through the run's pin and found the same right before; the boot id is part of it when the device gave one at the start), or sends it after a run whose stop followed a reconnect; or `crawl_run()` sends one ([when a crawl needs a person](docs/commands.md#when-a-crawl-needs-a-person)).
- A pressing crawl starts a program for the desktop notification without `--notify-desktop` or `[notify] desktop = true`, starts more than one, starts one for a stop reason other than those four, starts a program other than the one its system's row names, starts it through a shell, puts anything in the notification but the title `uicrawl` and the fixed words of the stop (no package, serial, path or text from the device), or on Windows puts that text into the PowerShell command line instead of the child's environment; or `crawl_run()` starts one ([a desktop notification](docs/commands.md#a-desktop-notification)).

[docs/safety.md](docs/safety.md) also lists known limits. For example, deny words see only the text, description, hint and resource id that `uiautomator` reports, so an icon-only button without them has no words to match ([what deny words cannot see](docs/safety.md#what-deny-words-cannot-see)). A limit as the docs describe it can go in an ordinary issue. If you find a security impact that the docs do not describe, report it privately.

How the screen is read, how input is sent and how the adb server is reached belong to [uiprobe](https://github.com/NekoBend/uiprobe), [uidrive](https://github.com/NekoBend/uidrive), [stateset](https://github.com/NekoBend/stateset) and [adbwire](https://github.com/NekoBend/adbwire). When you cannot tell where a problem lies, report it here.
