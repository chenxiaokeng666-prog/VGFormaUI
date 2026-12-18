# LinkButton

Issue: 4.30 · Status: built, manual checks open · Spec written at commit: d4056e0

## Purpose
A low-emphasis action or web link that reads as text: "3 files skipped, view", "About Catalog app", "Open the help
page". Not for the main action of a screen (Button) and not for moving between app sections (NavigationView or
SegmentedControl).

## Qt base
`QPushButton`, so `clicked`, `setEnabled`, shortcuts and mnemonic handling stay Qt's. The library paints it. It is
never a dialog's default button.

## Anatomy
Optional leading icon, label, focus ring. No fill and no border.

## Variants and sizes
- `underline`: `hover` (default) for standalone links, `always` for a link next to or inside body text, where colour
  alone would not identify it.
- Sizes sm / md / lg from `control_height` and `font_size`.

## States
| State | Visual change | Non-colour cue |
|---|---|---|
| rest | accent label | underline when `underline="always"` |
| hover | hover accent | underline, hand cursor |
| pressed | pressed accent | underline |
| focus (keyboard) | focus ring | ring and underline |
| disabled | muted label and icon | no underline on hover, arrow cursor |

## Tokens
`ThemeSnapshot.control("link_button")`: foreground, hover, pressed, focus, disabled foreground; radius, focus width,
padding, gap, and height, font size and icon size per size. Colours come from the accent roles, which pass 4.5:1 on
canvas and surface in every preset, mode and built-in accent (kept as a test).

## API
```python
LinkButton(text, parent=None, *, url=None, icon=None, size="md", underline="hover")
link.url() / set_url(value | None)
link.icon_name() / set_icon_name(name | None)
link.control_size() / set_control_size(value)
link.underline() / set_underline(value)
StatusBar.add_link(text, *, side="start", url=None, icon=None) -> LinkButton
```
- With a `url`, activating the link opens it in the user's default app and `clicked` still fires.
- `url` must be an absolute `http`, `https` or `mailto` URL. Other schemes raise `ValueError`: `file:` and custom
  schemes can start programs on Windows. An app that wants those connects `clicked` itself.
- `ValueError` for empty text, an unknown icon, size or underline mode.

## Keyboard
Tab to focus. Enter, keypad Enter and Space activate it once. Auto-repeat does not.

## Screen reader
Qt's push-button role, named by its text. With a `url`, the description is the address.

## Motion
None.

## Layout and text
One line. Shrinks and elides when narrow, with the full text as a tooltip while elided. The underline does not change
its size. Right-to-left puts the icon on the right.

## Gallery page
Both underline modes, icon, three sizes, disabled, a link beside body text, and one in a StatusBar.

## Tests
Mouse, Space and Enter activation, auto-repeat, URL opening and rejected schemes, disabled, validation, elision,
painted underline and tokens, contrast over presets and accents, `StatusBar.add_link`.

## Open questions
None.
