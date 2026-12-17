# ScrollArea

Issue: 4.33 · Status: agreed · Spec written at commit: 7625d29

## Purpose
Scroll a page, panel or form that may not fit, with the theme's scrollbars. Not for long lists of records: use
`VirtualList`, which does not build a widget per row.

## Qt base
`QScrollArea`, frameless, transparent and widget-resizable. Every Qt method is unchanged, including
`ensureWidgetVisible`.

## Anatomy
```
.----------------------.
| content            | |
| (any widget)       # |   scrollbar, only when needed
|                    | |
'----------------------'
```

## Variants and sizes
- `axis`: `vertical` (default), `horizontal` or `both`. On an axis that does not scroll, the area is never narrower
  (or shorter) than its content needs, so nothing is clipped out of reach.
- `stable_gutter`: reserve the vertical scrollbar's width while it is hidden, so content that grows past the bottom
  does not jump sideways. Off by default.

## States
| State | Visual change | Non-colour cue |
|---|---|---|
| fits | no scrollbar, not a tab stop | |
| overflows | themed scrollbar | the scrollbar |
| overflows, keyboard focus | focus ring around the area | ring |
| scrollbar hover, pressed | handle colour | pointer position |

## Tokens
`ThemeSnapshot.control("scrollbar")`, shared with the library's other scrollbars. Adds `focus` and `focus_width` for
the ring. A `style` reaches this area's own two scrollbars and not scrollbars inside its content.

## API
```python
ScrollArea(content=None, parent=None, *, axis="vertical", stable_gutter=False, style=None, look=None)

area.axis() / set_axis(value)
area.stable_gutter() / set_stable_gutter(bool)
area.scroll_to_start() / scroll_to_end()      # top and bottom; left and right when axis is horizontal
```
`ValueError` for an unknown axis. No new signals: the scrollbars' `valueChanged` already covers it.

## Keyboard
An area that overflows and has no focusable control inside is a Tab stop: arrows, Page Up, Page Down, Home and End
scroll it. With controls inside it is not a stop; Qt scrolls the focused control into view. A click never gives the
area the ring.

## Screen reader
Qt's scroll area role. The app names it if it is a Tab stop, with `setAccessibleName`.

## Motion
None.

## Layout and text
Right-to-left puts the scrollbar and the gutter on the left.

## Gallery page
Scroll area: long text, a horizontal strip, a styled scrollbar. The gallery's own pages and the Settings example use
the component.

## Tests
Axes, overflow and fit, tab stop rules, keys, gutter, minimum size, transparency, styling and non-leaking styling.

## Open questions
None.
