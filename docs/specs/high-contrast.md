# High contrast

Issue: 7.3 (also 8.6) · Status: built, manual checks open · Spec written at commit: 318e920

## Purpose
Make apps built with the library usable for people who need strong contrast, in two ways:

1. A bundled `high-contrast` preset (light and dark) that an app or its user can pick like any other preset.
2. When the operating system's high-contrast mode is on, the library follows it without the app doing anything,
   using the user's own system colours, and restores the app's theme when the mode is turned off.

## Behaviour while following the system
- Colours come from Windows: window, window text, highlight, highlight text, grey text and hot light. Where the
  platform reports high contrast but no colours can be read, the bundled preset's colours for the mode are used.
- The mode (light or dark) follows the luminance of the system window colour.
- The app's preset, accent, colour overrides and component colour overrides are kept but not shown. Its metrics
  (sizes, spacing, radii, density), fonts and component metrics stay in effect, so the layout does not move.
- Theme changes the app makes meanwhile are stored and appear when high contrast goes off.

## Colour rules
- Text, muted text and every border use the system text colour. There are no decorative low-contrast borders.
- Status roles (danger, warning, success, info) use the text colour. Components already carry status in text or
  icon shape.
- The selection fill is the system highlight mixed into the window colour, only as far as normal text on it keeps
  4.5:1. Icons, check marks and markers that sit on a selection therefore need no special cases.
- The accent is the system highlight if it reads at 4.5:1 on the window, otherwise hot light, otherwise text.

## Tokens
No new component tokens. `ThemeSnapshot.high_contrast` is True while system high-contrast colours are applied.

## API
```python
manager.set_follow_system_contrast(enabled: bool)   # default True
manager.follows_system_contrast -> bool
manager.snapshot.high_contrast -> bool
manager.set_preset("high-contrast")
```

## Detection
`QStyleHints.accessibility().contrastPreference()` and its change signal. System colours are read with `GetSysColor`
on Windows.

## Gallery
The preset appears in both theme pickers.

## Tests
Contrast of the preset's roles in both modes; the mapping for the four Windows 11 contrast themes and for unreadable
highlights; on, off and on again with the app's theme restored; changes made while active; opting out; metrics kept;
no colours available. By hand: turning Windows high contrast on and off with the gallery open, and switching between
two Windows contrast themes.

## Open questions
None.
