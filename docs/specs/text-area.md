# TextArea

Issue: 4.3 · Status: agreed · Spec written at commit: ccfa5a2

## Purpose
Several lines of plain text: notes, a description, a message. Optionally with a character limit and counter. Not for
rich text or code editing, and not for one line (use `TextInput`).

## Qt base
`QPlainTextEdit`, so selection, undo, the context menu, input methods and every Qt method and signal are unchanged.
Tab moves focus instead of typing a tab.

## Anatomy
```
.--------------------------------.
| Text wraps and scrolls...      |
|                                |
|                      120 / 200 |   counter, only with max_length
'--------------------------------'
```

## Variants and sizes
`rows` (default 4) sets the natural height in lines. It grows with the layout.

## States
| State | Visual change | Non-colour cue |
|---|---|---|
| rest, hover, focus, read-only, disabled | as `TextInput` | as `TextInput` |
| error | danger border | message as accessible description; show it with `FormField` |
| over the limit | danger border, counter in the error style | counter reads "12 over the limit" |

## Tokens
`ThemeSnapshot.control("input")`, shared with `TextInput`. No new tokens.

## API
```python
TextArea(text="", parent=None, *, placeholder="", rows=4, max_length=None, style=None, look=None)

area.error_changed                   # Signal(str), "" when cleared
area.over_limit_changed              # Signal(bool), state signal
area.error() / set_error(message)
area.rows() / set_rows(n)
area.max_length() / set_max_length(n | None)
area.is_over_limit()
```
- The limit is soft. Text is never truncated: cutting a paste short loses words without the user noticing. The app
  checks `is_over_limit()` before it saves.
- Length is counted in characters as Python counts them (code points).
- `ValueError` for `rows` or `max_length` below 1.

## Keyboard
Qt's editing keys. Tab and Shift+Tab move focus. Enter inserts a line.

## Screen reader
Named by its `FormField` label. Crossing the limit is announced once, politely; typing further is not.

## Motion
None.

## Layout and text
The counter has its own strip inside the border, so it never covers text and never changes height while typing.

## Gallery page
On Inputs: a notes field in a `FormField` with a limit of 120.

## Tests
Options, rows and height, counter text, crossing the limit both ways, no truncation, error and limit together, Tab,
FormField, styling.

## Open questions
None.
