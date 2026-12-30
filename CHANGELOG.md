# Changelog

## Unreleased

- The crawl no longer presses an element that the device reports as editable, whatever its class. Until now it knew text fields only by their class name and password fields by their flag, so it could press a text field drawn by a custom control. Such an element, and a row whose press point lies on one, is now refused with the reason `text_input`. No setting turns this off.
