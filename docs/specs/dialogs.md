# ContentDialog and ConfirmDialog

Issues: 4.19, 4.20 · Status: agreed · Spec written at commit: ed99731

## Purpose
- **ContentDialog** asks for something, or shows something, that must be dealt with before the user goes on: rename a
  collection, choose export options, "Save changes?".
- **ConfirmDialog** asks before an action that is hard or impossible to undo: delete, remove, reindex.

If the user does not have to answer now, use InfoBar or Toast. If the action is easy to undo, do it and offer Undo in
a toast; do not confirm it.

## Qt base
`ContentDialog` subclasses `QDialog` (frameless, window-modal when it has a parent). Modality, the focus loop, Escape,
`open()` / `exec()`, `accepted` / `rejected` / `finished` and the dialog accessibility role are Qt's.
`ConfirmDialog` subclasses `ContentDialog`.

## Anatomy
```
+------------------------------------------+
| Title                                    |
|                                          |
| Message, wrapping as needed.             |   message and content scroll together
| [ caller's content widget ]              |   when they are taller than the window
|                                          |
|           [Primary] [Secondary] [Cancel] |   buttons never scroll away
+------------------------------------------+
```
While a dialog with a parent is open, the parent window is dimmed. The dialog is centred on the parent window and
stays centred when the window moves or resizes.

## Variants
- ContentDialog: primary button, optional secondary button, optional cancel button.
- ConfirmDialog: `danger=True` makes the confirm button the danger variant and opens with Cancel focused.
  `type_to_confirm="REINDEX"` adds a field and keeps confirm disabled until exactly that text is typed (surrounding
  spaces ignored, case significant).

## Behaviour
- Escape, Alt+F4 and the cancel button all reject.
- While the primary button is disabled, `accept()` does nothing. For a typed confirmation this is the guarantee: no
  path, including code, accepts before the text matches.
- Enter in the typed field confirms when the text matches and otherwise does nothing.
- A typed confirmation is empty again each time the dialog opens.
- When the dialog closes, focus is back where it was in the parent window.

## Tokens
`ThemeSnapshot.control("dialog")`: background, border, scrim, radius, border width, padding, gap, width and the margin
kept from the parent window's edges.

## API
```python
dialog = ContentDialog(title, parent=None, *, message="", primary_text="OK", secondary_text="",
                       cancel_text=None)        # None: a translated "Cancel". "": no cancel button
dialog.set_content(widget)                      # shown under the message
dialog.set_primary_enabled(False)               # for validation
dialog.accepted.connect(save); dialog.open()
dialog.choice()                                 # "primary", "secondary", "cancel"; "" while open
signal: secondary_triggered()

confirm = ConfirmDialog(title, parent=None, *, confirm_text, message="", cancel_text=None, danger=False,
                        type_to_confirm="")
confirm.accepted.connect(delete_collection); confirm.open()
```
An empty title, `primary_text` or `confirm_text` raises `ValueError`. There is no default for `confirm_text`: the
button should name the action ("Delete"), not say "OK".

## Keyboard and screen reader
The dialog is named by its title and described by its message. Initial focus: the first control in the content if
there is one, otherwise the primary button; Cancel for a danger confirmation; the field for a typed one. Tab stays
inside the dialog.

## Layout and text
Width is the token width, or less in a narrow window. Title and message wrap and are plain text. Button order follows
Windows and mirrors in right-to-left.

## Gallery page
"Dialogs": a plain message, a form with validation, save / don't save / cancel, a danger confirmation and a typed one.

## Tests
Each way of closing and its `choice()`; disabled primary; typed matching, Enter and reopening; initial focus for each
kind; focus return; scrim lifetime; centring, narrow and short windows; contrast in every preset.

## Open questions
None.
