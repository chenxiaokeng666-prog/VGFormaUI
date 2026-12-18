# TitleBar

Issue: 4.26 (also 7.1) · Status: built, manual checks open · Spec written at commit: 313a95a

## Purpose
A themed window caption that can hold app controls (a search box, a badge, a button), as the catalog app's does. Apps that
are happy with the standard Windows title bar should not use it.

## Qt base
A `QWidget` installed as the menu widget of a `QMainWindow`. The window stays an ordinary framed window: there is no
`FramelessWindowHint`. On Windows a native event filter removes only the caption strip (`WM_NCCALCSIZE`) and answers
`WM_NCHITTEST`, so Windows itself keeps doing:

- dragging, double-click to maximise, drag to a screen edge
- resizing from all edges, the shadow and rounded corners
- the system menu (icon click, right-click on the caption, Alt+Space)
- Snap layouts, because the maximise button is reported as `HTMAXBUTTON`

## Fallback
Where the Windows frame cannot be customised (another OS, another Qt platform plugin, or `custom=False`) the native
title bar stays. The widget then shows only the app's own controls as a row under it, and hides itself if there are
none. App code is the same in both cases.

## Anatomy
```
| icon  Title   [start widgets]        (drag)        [end widgets]  _  □  X |
```

## States
| State | Visual change | Non-colour cue |
|---|---|---|
| window inactive | muted title | text only; matches Windows |
| caption button hover / pressed | fill behind the glyph; close turns danger | filled shape |
| maximised | maximise glyph becomes restore | glyph |
| full screen | the bar is hidden | |
| window cannot maximise or minimise | that button is hidden | |

## Tokens
`ThemeSnapshot.control("title_bar")`: background, border, foreground, inactive foreground, glyph, hover, pressed, close
hover and pressed; height, button width, glyph size and width, icon size, font size, padding, gap, border width.

## API
```python
bar = TitleBar(window, *, custom=True)      # window: QMainWindow; installs itself as its menu widget
bar.add_widget(widget, *, side="start")     # or side="end"
bar.is_custom_frame() -> bool               # False in the fallback
TitleBar.is_supported() -> bool
```
- Title and icon follow `windowTitle` and `windowIcon`; there are no setters for them.
- `TypeError` if `window` is not a `QMainWindow`. `RuntimeError` if it already has a menu bar or menu widget, so an
  existing menu is never replaced silently. `ValueError` for an unknown side.

## Keyboard
Caption buttons do not take focus, as in Windows: Alt+Space, Alt+F4 and Win+arrows do their work. Host widgets are in
the normal Tab order.

## Screen reader
Caption buttons are named Minimise, Maximise or Restore, and Close (translated).

## Motion
None of its own.

## Layout and text
The title elides first. Empty parts of the bar, the title and widgets marked `WA_TransparentForMouseEvents` drag the
window; other host widgets receive their own clicks.

## Gallery page
A button that opens a sample window with a search box and a badge in its title bar.

## Tests
Offscreen: validation, fallback, title and icon following the window, button visibility and actions, hit-test
regions, painted tokens, full screen. On Windows: `tools/titlebar_check.py` checks the real frame, hit-test answers,
maximise, restore and close. By hand: Snap layouts flyout, mixed-DPI monitors, auto-hide taskbar, Narrator.

## Open questions
None.
