# What a crawl does and does not do

## What a crawl presses and what it never presses

The preview and the pressing crawl use the same rules, and the pressing crawl adds live checks before each send (the pin, the window at the tap point, the focus, the time limit). The rules below are defaults: the settings file holds the words and switches, with the keys named here (see [Settings file](settings.md)). The reasons are listed in [Crawling an app](crawl.md).

Where it presses:

- Only on an emulator. A device that is not an emulator, or whose check cannot be read, is refused (exit 17) unless `--allow-real-device` is given. The settings file cannot give that permission: it is needed on every run.
- By default only in the app named on the command line. A screen of another package gets no tap; the crawl starts the app again instead. Packages named under `[rules] also_target` count as the app (never `com.android.systemui` or the home app); see [Listing more apps](safety.md#listing-more-apps-also_target).
- By default only where the window at the tap point passes as the app's, read right before the tap. [Which window takes the press](safety.md#which-window-takes-the-press) says which other windows can pass too. `--no-tap-window-check` turns this off, and a window can still change between the read and the tap.
- Not in the screen-edge areas, where a press would pull the status bar or a gesture. The sizes are the settings `edge_top_px`, `edge_bottom_px` and `edge_side_px` (24, 32 and 30 in the file `init` writes; they come from an API 36 emulator).

What it does not press:

- By default, anything with a deny word (`[deny] words`) in its text, description, hint or resource id. The built-in list has Japanese, English, Chinese, Spanish and French words for buying, paying, sending, deleting, signing in and out, turning things off and more. `[deny] except` and `[deny] except_phrases` let words and named rows through; both are empty by default.
- Confirm buttons (`[confirm] words`: "OK", "Yes", "Allow", ...) when a deny word is anywhere on the screen, and the positive button of a dialog (`refuse_dialog_confirm`, default `true`).
- Every element of a screen that holds an irreversibility phrase (`[irreversible] phrases`: "cannot be undone", `元に戻せません`, ...), while `refuse_irreversible_screens` is `true` (the default).
- By default, switches, checkboxes and radio buttons and rows that hold one (`skip_toggles`), and sliders and rows that hold one (`skip_sliders`), because a tap changes a value.
- Text fields that it recognises and password fields, always: no setting turns this off. An element counts as a text field when `uiautomator` reports it as editable or when the last part of its class name (after the last `.` and `$`), in any case of letters, contains `EditText` or `AutoCompleteTextView` or is `SearchAutoComplete`, and as a password field when it has the `password` flag. A custom control with none of these signs is not recognised and can be pressed. Not every device's `uiautomator` reports `editable`; there the class name and the `password` flag are the only signs. The crawl never types: it sends only taps, BACK, the app's start and stop, and, if you ask, wheel scrolls and one vibration after the run (`--notify-device`).
- By default, elements with no label (`tap_unlabeled`, `--tap-unlabeled`), elements whose label is only a number (`skip_number_only`) and toolbar up buttons (`skip_navigate_up`). Disabled elements, covered elements and permission dialogs are not pressed either.

When it sends BACK:

- On a screen of the app, to go back or close the keyboard. It goes only to a window of the app, judged at the last read before the key (the focus can change after that).
- On a screen of another app only with `--back-on-other-screens` or the setting `back_on_other_screens = true` (`--no-back-on-other-screens` turns it off for one run). That BACK reaches whichever window has the focus, so it is off by default.

Scrolling:

- Off by default. `--scroll` or `scroll_lists = true` turns a mouse wheel over a list on a screen with nothing left to press (or at the depth limit), one way only, never a swipe, and only when the device's `input` usage lists the wheel scroll (see [A wheel scroll from the crawl](safety.md#a-wheel-scroll-from-the-crawl)).

Limits and restart:

- The file `uicrawl init` writes sets 300 actions, 30 minutes and a depth of 5 screens on one path (`[limits]`, or `--actions`, `--minutes` and `--depth`). A run can stop earlier for other reasons, and a read in progress can run past the time limit (see [Pressing crawl](crawl.md#pressing-crawl---press)).
- By default it force-stops the app first, which loses unsaved state. `--no-restart` skips only that first force-stop: the launcher activity is still started, and later relaunches still force-stop the app.

Records:

- By default the run folder keeps the screens' texts (row names, labels and other visible text), so it can hold what the app showed. `--no-record-text` (or `record_text = false` in the settings file) keeps all screen texts out of it.
- Password fields are never written to the run folder with their text (no switch). Screenshots (`--screenshots`) are pixels and can show a password's characters; `--no-record-text` refuses them.

## Known limits

The guards are word lists and structure checks on what `uiautomator` reports. They cannot see pixels, icon-only buttons without labels, or what a press leads to. Words over-block (`Posture` begins with `post`). Details and accepted limits: [Safety](safety.md).

## Not supported

- Crawling an app on a rotated display (landscape): every tap is refused while the check is on.
- A foldable's cover screen: while it has the focus, the foreground app is unknown and nothing is pressed.
- Operating an app by typing, long presses or swipes in a crawl. Other ways of operating the app are planned.
- Signing in or filling forms in a crawl: it never types, and its deny words refuse sign-in and buying buttons.
- Host names for the adb server (an IP address or `localhost` only).
