# PopupSurface

Issue: 2.11 · Status: built (internal) · Spec written at commit: 84006c8

## Purpose
One floating surface for everything that opens next to a control: Menu, ContextMenu, the ComboBox popup,
Flyout, AutoSuggestBox and CommandBar overflow. It owns placement, the themed frame and shadow, dismissal and
focus return, so those components don't each solve them again.

Internal (`components/_popup.py`, not exported) until Menu has proved the API. Apps should not use it directly.
Tooltip is not a PopupSurface (it never takes input) but shares its placement function.

## Qt base
`QWidget` with `Qt.Popup`, frameless and translucent. Qt's popup handling gives outside-click dismissal and
the popup stack for submenus.

## Anatomy
A transparent margin that holds the shadow, a rounded surface with a 1 px border, and a content layout inset by
the padding token. Placement is computed for the visible surface; the shadow margin may extend past the anchor.

## Placement
`place_popup(anchor, size, work, gap, rtl)`:
- below the anchor, leading edges aligned (right edges in right-to-left)
- above the anchor when it would cross the bottom of the screen's work area
- finally clamped inside the work area of the screen that holds the anchor's centre

## States
Open or closed. Hover, pressed and selection belong to the content.

## Tokens
`ThemeSnapshot.control("popup")`
| Token | Default from |
|---|---|
| background | surface |
| border | border |
| shadow | black at 14% (light) or 31% (dark); fixed, because no semantic role is a shadow |
| radius | radius.lg |
| border_width | border.standard |
| padding | spacing.1 |
| anchor_gap | spacing.1 |
| shadow_size | spacing.3 |

## API
```python
PopupSurface(parent=None)
popup.content_layout() -> QVBoxLayout
popup.open_for(anchor: QWidget) -> None      # place next to a widget and show
popup.open_at(point: QPoint, owner: QWidget) # context menus: place at a global point
popup.closed                                 # state signal, after the popup hides for any reason
```

## Keyboard
Escape closes. On close, focus returns to the widget that had it when the popup opened, if that widget still
exists and can take focus. Arrow keys and Tab belong to the content.

## Screen reader
No role of its own beyond a popup window. The content supplies role and name (Menu will expose a menu role).

## Motion
None in this version. Fade-in comes with Menu and must respect reduced motion.

## Layout and text
Size follows the content's size hint, limited to the work area. Direction follows the anchor.

## Gallery page
None while internal. It is first shown through Menu.

## Tests
Placement below, above, right-to-left and clamped; Escape; focus return; anchor deleted while open; token
overrides; theme change while open.

## Open questions
None. Scrolling for content taller than the screen is left to Menu.
