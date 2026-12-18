# StatusBar

Issue: 4.25 · Status: built, manual checks open · Spec written at commit: adf2e6f

## Purpose
The persistent strip along the bottom of an app window: library and engine state on the leading side, progress while
work runs, small meters and app info on the trailing side. Catalog app uses it for its image count, AI state, indexing
progress and memory meter. Not for messages that need an answer (a dialog) or for blocking work (LoadingOverlay).

## Qt base
`QStatusBar`, so it works with `QMainWindow.setStatusBar` or in any layout. Qt's model is kept: leading widgets
(`addWidget`) give way to a temporary message from `showMessage`, permanent widgets (`addPermanentWidget`) stay on
the trailing side. The library paints the background, top hairline and message text.

## Anatomy
```
| (icon) 12,480 images   (icon) AI ready   [ host widgets, may stretch ]        [meter]  v1.4 |
  leading StatusItems                                                           trailing
```
A `StatusItem` is an optional icon and one line of text. Any other widget can sit beside it.

## Variants and sizes
One size. Height follows `control_height.md`, so density applies. Items have a `tone`.

## States
| Tone | Icon | Non-colour cue |
|---|---|---|
| neutral | none, unless one is given | text |
| info | info | icon shape |
| success | success | icon shape |
| warning | warning | icon shape |
| danger | error | icon shape |
| busy | refresh | icon shape; no animation |

Text stays in the muted foreground for every tone. Items are not interactive, so they have no hover or focus state.

## Tokens
`ThemeSnapshot.control("status_bar")`: background, border, foreground, message, icon and one colour per tone; height,
border width, font size, icon size, padding and gap. Defaults are in `theme/controls.py`.

## API
```python
StatusBar(parent=None)
bar.add_item(text="", *, side="start", tone="neutral", icon=None, reserve="") -> StatusItem
StatusItem(text="", parent=None, *, tone="neutral", icon=None, reserve="")
item.tone() / set_tone(value)
item.icon_name() / set_icon_name(name | None)      # replaces the tone's default icon
item.reserved_text() / set_reserved_text(sample)   # never narrower than this text
```
- `StatusItem` is a `QLabel`: `text()` / `setText()` are Qt's.
- `side` is `"start"` or `"end"`. Invalid sides, tones and icon names raise `ValueError` and add nothing.
- All `QStatusBar` methods and signals keep working. No new signals.
- Clickable entries are not items; add a button (LinkButton, 4.30, once built).

## Keyboard
None of its own. Host buttons in the bar take focus as usual.

## Screen reader
Qt's status bar role. An item's name is its text and its description is the translated tone name. Updates are not
announced, because counts change continuously.

## Motion
None.

## Layout and text
An item shrinks and elides when the window is narrow, and shows its full text as a tooltip only while elided.
`reserve` keeps changing numbers from moving their neighbours. Right-to-left mirrors the sides and the icon.

## Gallery page
All six tones, a changing count with `reserve`, a progress group, a trailing meter, and a temporary message.

## Tests
Sides, message hiding leading items only, tones and accessible description, icons, validation, reserve, elision and
tooltip, token overrides, painted background and border, right-to-left, `QMainWindow` hosting.

## Open questions
None.
