# Menu

Issue: 4.21 · Status: built · Spec written at commit: 97b2d51

## Purpose
Command menus: a button's dropdown, a context menu on a list or image, and submenus. Catalog app uses them for result
and folder actions and for the service menu. Not for choosing a form value: use ComboBox or RadioGroup.

## Qt base
`QMenu`. Qt keeps keyboard navigation, submenu handling, mnemonics, QAction state and the accessible menu roles.
The library replaces only the painting. It shares the surface and shadow painting with PopupSurface but is not
hosted inside one.

## Anatomy
Shadow margin, rounded surface, then one row per action: leading gutter (icon or check mark), label, trailing
shortcut or submenu chevron. Separators are a hairline.

## Variants and sizes
One size. Row height follows `control_height.md`, so density applies.

## States
| State | Visual change | Non-colour cue |
|---|---|---|
| rest | label on the surface | |
| hover / keyboard-current | rounded selection fill | filled shape |
| checked | check mark in the gutter | check mark |
| disabled | muted label and icon, no fill | Qt reports it unavailable to assistive technology |
| submenu | trailing chevron | chevron |

## Tokens
`ThemeSnapshot.control("menu")`; defaults are listed in `theme/controls.py`. The shadow default is the same fixed
value as `popup`.

## API
```python
Menu(title="", parent=None)
menu.add_item(text, *, icon=None, shortcut=None, checkable=False, checked=False, enabled=True) -> QAction
menu.add_submenu(title, *, icon=None) -> Menu
menu.attach_to(widget)          # use as that widget's context menu
```
- `icon` is a library icon name or a `QIcon`. An unknown name raises `ValueError` and adds nothing.
- All `QMenu` methods and signals keep working, including `addAction`, `addSeparator` and `triggered`.
- User-action signal: Qt's `QAction.triggered`. No new signals.

## Keyboard
Qt's: Up/Down, Right/Left for submenus, Enter to trigger, Escape to close, `&` mnemonics. The Menu key and Shift+F10
open an attached context menu.

## Screen reader
Qt's menu and menu-item roles, names from the action text.

## Motion
None in this version.

## Layout and text
Width follows the longest label plus shortcut. Right-to-left mirrors the gutter, shortcut and chevron. The window is
shifted by the shadow margin so the visible surface opens where Qt placed the menu.

## Gallery page
Menus: a button dropdown with icons, shortcuts, a checkable item, a disabled item and a submenu, plus a context-menu
area.

## Tests
Triggering by keyboard, disabled items, checkable state, submenu type, context-menu attachment, unknown icon, token
overrides, painted selection and check mark, right-to-left, theme change.

## Open questions
None.
