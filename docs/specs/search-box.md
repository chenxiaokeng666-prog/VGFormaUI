# SearchBox

Issue: 4.1 · Status: built, manual checks open · Spec written at commit: d545172

## Purpose
A search field: everything from a quiet filter above a list to the large pill in the middle of an app's start screen,
with room inside it for a mode picker, icon actions and a Search button. Not for entering ordinary values
(TextInput) and not for choosing from a fixed set (ComboBox). Suggestions while typing are a later component.

## Qt base
`QLineEdit`, so `text`, `setText`, `textChanged`, selection, undo, input methods and the context menu stay Qt's. The
buttons are children of the field, placed inside it, and the text margins keep the text clear of them.

## Anatomy
```
( (icon)  text or placeholder            (x)  [ Smart v ]  (camera)  [ Search ] )
  search  field                         clear     chip      actions    action button
```
Only the search icon and the field are always there. The clear button shows while there is text.

## Variants and sizes
- No variants. The parts that are added make the difference.
- `size`: `sm` and `md` match the other controls. `lg` is the tall hero field.
- Fully rounded by default; `style={"radius": ...}` changes that.

## States
| State | Visual change | Non-colour cue |
|---|---|---|
| rest | surface fill, control border | search icon |
| hover | stronger border | |
| focus | focus ring | thicker border, text caret |
| has text | clear button appears | the button |
| disabled | disabled fill and text | no caret, buttons disabled |
| read-only | as rest | no clear button |

The clear button's space is always reserved, so the text never moves when it appears.

## Tokens
`ThemeSnapshot.control("search_box")`: the input colours plus `icon`; radius (pill), border and focus widths, gap,
inset, and height, padding and font size per size.

## API
```python
SearchBox(label, parent=None, *, placeholder="", size="md", debounce_ms=300, action="", style=None, look=None)

box.query() -> str                       # the settled, trimmed query
box.query_changed                        # Signal(str)
box.search_requested                     # Signal(str)
box.flush()                              # settle now instead of waiting for the debounce
box.debounce_ms() / set_debounce_ms(ms)
box.control_size() / set_control_size(size)
box.action_text() / set_action_text(text)        # "" removes the button
box.chip_text() / set_chip(text, menu=None)      # "" removes the chip; a menu opens under it
box.chip_clicked                         # Signal()
box.add_icon_action(icon, accessible_name) -> IconButton
```
- `query_changed` is a state signal: it fires once the trimmed text has stopped changing for `debounce_ms`, whether it
  was typed or set, and never twice in a row with the same value. Clearing fires at once. `debounce_ms=0` is immediate.
- `search_requested` is a user-action signal: Enter or the action button, with a non-empty query. It settles the query
  first, so `query_changed` for that text has already fired. `setText` never causes it.
- Late results are the app's to discard: compare the query a result belongs to with `box.query()`.
- `ValueError` for an empty label, an unknown size or icon, or a negative debounce.

## Keyboard
- Enter requests a search. Escape clears the field if it has text, and otherwise is left for the parent (so it can
  still close a dialog).
- Tab goes from the field to the buttons inside it in visual order. The clear button is skipped: Escape does its job.
- Text still being composed by an input method is not part of the query.

## Screen reader
Qt's editable-text role, named by `label`. Inner buttons have their own names; the clear button is "Clear search".

## Motion
None.

## Layout and text
The placeholder defaults to the label. Right-to-left mirrors the whole field. The minimum width fits the buttons and a
short query.

## Gallery page
Three sizes, the hero composition with chip, camera and Search button, a live readout of both signals, disabled.

## Tests
Debounce, flush, clear, duplicates, Enter and button, empty query, Escape both ways, IME preedit, chip and menu, icon
actions, text margins with and without parts, RTL, sizes, styling.

## Open questions
None.
