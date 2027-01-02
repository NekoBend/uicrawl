# Changelog

## Unreleased

- The crawl no longer presses an element that the device reports as editable, whatever its class. Until now it knew text fields only by their class name and password fields by their flag, so it could press a text field drawn by a custom control. A clickable element that is editable, or whose press point lies on an editable one, is now refused with the reason `text_input` (on a screen too large to be judged nothing is pressed anyway). No setting turns this off.
- A pressing crawl that stopped because the folder for the screen dump could not be made on the device now says so in its closing note. Until now the note advised to avoid the screen, which is not the cause. `failed_dumps` of the Python result names this case `folder`; it was `missing`.
- `uicrawl tree --json`: a row that was pressed no longer shows the skip reason of another element of the screen that looks the same, when the records tell the two apart. The same holds with `--why` for a pressed row that was merged with its version cut off at the bottom of a list. Runs without recorded texts are shown as before.
