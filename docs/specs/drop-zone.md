# DropZone

Issue: 4.9 · Status: agreed · Spec written at commit: a37584e

## Purpose
An area that takes files or folders from the user: dropped from Explorer, picked in a file dialog, or pasted. Catalog app
uses it for "search by photo". Not for a single path in a form, and not for reordering items inside the app.

## Qt base
`QFrame` holding an icon, two `Text` lines and a `Button`. The Button is the keyboard and screen-reader way in; a
click anywhere else on the zone does the same thing. It never reads or moves the files: it hands paths to the app.

## Anatomy
```
.- - - - - - - - - - - - - - - - - - - -.
|                 (icon)                |
|         Drop photos here              |   title
|      PNG or JPG, up to 40 files       |   message, also where a refusal is explained
|           [ Choose files ]            |   button
'- - - - - - - - - - - - - - - - - - - -'
```

## Variants and sizes
- `accept`: `files` (default) or `folders`.
- One size. It fills the width it is given; `style` changes padding and radius.

## States
| State | Visual change | Non-colour cue |
|---|---|---|
| rest | faint accent tint, dashed border | dashes |
| hover | stronger border | hand cursor |
| drag, would be accepted | accent border, stronger tint | border turns solid and thicker |
| drag, would be refused | danger border | solid border, message says why, forbidden cursor |
| after a refused or partial drop | message in the error style | the message text |
| disabled | disabled fill and border | button disabled, drops and clicks ignored |

The message is one `Text` that changes its words, so showing a refusal adds no new row.

## Tokens
`ThemeSnapshot.control("drop_zone")`: background, border, hover border, accent, danger, icon, disabled fill and border;
radius, border and active widths, padding, gap, icon size, tint and active-tint opacity.

## API
```python
DropZone(title, parent=None, *, message="", button_text="Choose files", icon="upload", accept="files",
         extensions=(), max_items=None, directory="", style=None, look=None)

zone.paths_selected                  # Signal(list[str]): at least one usable path, from a drop, the dialog or a paste
zone.paths_rejected                  # Signal(list[str]): what was refused, after a drop, dialog or paste
zone.image_pasted                    # Signal(QImage): the clipboard held a picture and no files (a screenshot)
zone.directory_changed               # Signal(str): where the dialog will open next, for the app to remember

zone.open_dialog()
zone.paste() -> bool                 # take files or a picture from the clipboard; False if it held neither
zone.add_drop_target(widget)         # also take drops over another widget, such as the whole window
zone.title() / set_title(text)
zone.message() / set_message(text)
zone.extensions() / set_extensions(values)      # (".png", "jpg") -> (".png", ".jpg"); empty means any file
zone.max_items() / set_max_items(n | None)
zone.directory() / set_directory(path)
```
- All four content signals come from user actions. `directory_changed` is a state signal.
- With `max_items`, the first `n` usable paths are selected and the rest are rejected.
- When anything is refused the message says why, in words: the allowed types, or the limit. The next clean selection,
  or `set_message`, puts the normal message back.
- While a drag is over the zone only names are checked (extension, count). Existence is checked on drop, so hovering
  files from a slow network share does not freeze the window.
- `ValueError` for an empty title, an unknown icon or `accept`, or `max_items` below 1.

## Keyboard
Tab reaches the button; Space or Enter opens the dialog. Ctrl+V pastes while focus is in the zone. An app that wants
Ctrl+V window-wide connects its own shortcut to `paste()`. Cancelling the dialog changes nothing.

## Screen reader
The button is named by its text and described by the title. A refusal is announced once, politely.

## Motion
None.

## Layout and text
Centred column; title and message wrap. Right-to-left needs no mirroring beyond Qt's text direction.

## Gallery page
A photo zone with a type filter and a limit, a readout of what was selected and refused, a folder zone, disabled.

## Tests
Extension normalising and filtering, limits, folders, missing files, non-local URLs, drag states, drop, click, button,
dialog and cancel, directory memory, paste of files and of an image, extra drop targets, disabled, styling.

## Open questions
None.
