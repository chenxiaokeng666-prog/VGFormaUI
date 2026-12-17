# PasswordInput

Issue: 4.2 · Status: agreed · Spec written at commit: ccfa5a2

## Purpose
A password, token or secret key, hidden while typed, with a button to check what was entered. It does not judge
strength or store anything.

## Qt base
`TextInput` (a `QLineEdit`) in Password echo mode, with an `IconButton` placed inside it. `QLineEdit`'s own action
buttons cannot take keyboard focus, so they are not used.

## Anatomy
```
[ ••••••••••••               (eye) ]
```

## Variants and sizes
`sm`, `md`, `lg`, as `TextInput`.

## States
| State | Visual change | Non-colour cue |
|---|---|---|
| hidden | bullets, eye icon | bullets |
| revealed | plain text, crossed-out eye | the text itself, the icon shape |
| disabled | as `TextInput`, button disabled | returns to hidden |
| error, hover, focus | as `TextInput` | as `TextInput` |

## Tokens
`input` and `icon_button`. No new tokens.

## API
```python
PasswordInput(text="", parent=None, *, placeholder="", size="md", revealable=True, style=None, look=None)

field.revealed_changed               # Signal(bool), state signal
field.is_revealed() / set_revealed(bool)
field.is_revealable() / set_revealable(bool)
field.reveal_button                  # the IconButton
```
- It returns to hidden when it is disabled, hidden or made not revealable. A secret is never left readable on a
  screen the user has navigated away from.
- `set_revealed(True)` does nothing while the field is disabled or not revealable.

## Keyboard
Tab goes from the field to the eye button; Space toggles it. Focus stays where it was for a mouse click.

## Screen reader
The button is named for what it will do: "Show password" or "Hide password". Qt reports the field as a password field.

## Motion
None.

## Layout and text
The text margin reserves room for the button, on the left in right-to-left layouts.

## Gallery page
On Inputs: a password in a `FormField`, one disabled.

## Tests
Masking, toggle by click and keyboard, button name, automatic re-hiding, not revealable, placement and RTL, sizes,
FormField error, styling.

## Open questions
None.
