# SegmentedControl

Issue: 4.24 · Status: built, manual checks open · Spec written at commit: cd808e8

## Purpose
Switch between a few views of the same place: the sections of a Settings screen, or "Grid / List". Catalog app uses it
for its Settings tabs. Not for document tabs that close or reorder (TabView, 4.28), not for app-level destinations
(NavigationView), and not for a form value with long option text (RadioGroup or ComboBox).

## Qt base
`QTabBar`, horizontal only. Qt keeps layout, Left/Right with disabled items skipped, right-to-left, the tab list and
tab accessible roles, and `currentChanged`. The library paints the tabs and the selection indicator.

## Anatomy
- `pill`: a bordered track; the selected item has a rounded filled indicator inside it.
- `underline`: a hairline baseline; the selected item has an accent bar on it.

Each item is an optional leading icon and a label.

## Variants and sizes
- Variants: `pill` (default), `underline`.
- Sizes: sm / md / lg from `control_height`, so it lines up with Button and ComboBox and follows density.

## States
| State | Visual change | Non-colour cue |
|---|---|---|
| rest | label on the track or baseline | |
| hover | rounded hover fill | filled shape |
| focus (keyboard) | focus ring around the selected item | ring |
| selected | indicator fill or accent bar | shape and semibold label |
| disabled item or control | muted label and icon, no hover | Qt reports it unavailable |

Labels are measured semibold, so selecting an item does not change any width.

## Tokens
`ThemeSnapshot.control("segmented_control")`: track, track border, indicator, indicator border, underline, baseline,
foregrounds per state, hover, focus, disabled colours; radii, heights per size, padding, gap, icon size, font size,
selected weight, indicator thickness and `motion`. Defaults are in `theme/controls.py`.

## API
```python
SegmentedControl(label, parent=None, *, variant="pill", size="md")
control.add_item(key, text, *, icon=None, enabled=True) -> int
control.current_key() -> str | None
control.set_current_key(key)
control.item_text(key) / control.set_item_text(key, text)
control.is_item_visible(key) / control.set_item_visible(key, visible)
control.variant() / set_variant(value)
control.control_size() / set_control_size(value)
```
- `selection_changed(str)`: the selected key changed, from the user or from code.
- `item_activated(str)`: the user selected another item with the mouse or the keyboard.
- `ValueError` for an empty label, an empty or repeated key, empty text or an unknown icon; `KeyError` for
  keyed item operations with an unknown key. A failed `add_item` adds nothing.
- Rename an item to show live counts without changing its key, selected state, height or position in the tab list.
  The full text is also its tooltip. Hide and restore items without removing them; equal-width sizing ignores hidden
  items. Hiding the selected item lets Qt choose another visible item. If all are hidden, `current_key()` is None;
  use Qt's `currentIndex()` for native index behavior. The library's keyed selection setter rejects a hidden key.
- `QTabBar` methods and signals keep working. To show pages, connect `currentChanged` to
  `QStackedWidget.setCurrentIndex`.

## Keyboard
Tab focuses the control once. Left/Right move the selection (mirrored in right-to-left), Home/End go to the first and
last enabled item. The mouse wheel does not change the selection, so scrolling a page over the control is safe.

## Screen reader
Qt's page-tab-list role with the required label as its name; items are page tabs named by their text.

## Motion
The indicator slides to the new item over `motion` with the theme easing. Instant with reduced motion or while hidden.

## Layout and text
Items take their natural width. When there is not enough room they shrink and elide; the full label is the item's
tooltip. Right-to-left mirrors item order and icon side.

## Gallery page
Both variants with icons, a disabled item, the three sizes, a disabled control, and one wired to a page stack.

## Tests
Keys and signals, user versus programmatic changes, disabled items, Home/End, wheel, validation, stable widths,
removal, token overrides, painted indicator, motion and reduced motion, right-to-left, theme change.

## Open questions
None.
