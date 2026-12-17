# InfoBar and Toast

Issues: 4.13, 4.14 · Status: agreed · Spec written at commit: 66d8b47

## Purpose
Two ways to tell the user something without blocking them.

- **InfoBar** is part of the page and stays until the condition ends or the user dismisses it: "This folder is
  offline", "Your trial ends in 3 days".
- **Toast** floats over a corner of the window and is about something that just happened: "Backup finished",
  "3 files moved. Undo".

Neither is for a decision the user must make before continuing; that is ContentDialog / ConfirmDialog (4.19, 4.20).

## Qt base
Both are `QFrame` subclasses sharing one private base (`components/_notice.py`) with native children: `Text`,
`Button` and `IconButton`. `Toaster` is a `QObject` owned by the host widget. Toasts are child widgets of the host,
not top-level windows, so they cannot steal activation or outlive the window.

## Anatomy
```
+------------------------------------------------+
| (icon)  Title                               [x] |
|         Message, wrapping as needed             |
|         [Action]                                |
+------------------------------------------------+
```

## Variants
`tone`: `info`, `success`, `warning`, `danger`. The icon shape differs per tone, and the tone is spoken, so meaning
never depends on colour. InfoBar is tinted with its tone. Toast sits on the elevated surface, because it floats over
unknown content.

## Behaviour
- InfoBar never dismisses itself. `dismiss()` or the close button hides it and emits `dismissed`; `show()` brings it
  back.
- A toast dismisses itself after the Toaster's `duration_ms` (default 5000), except a `danger` toast or one with an
  action, which stay until dismissed. `duration_ms` on `show_toast` overrides both; `0` means stay.
- The countdown pauses while the pointer is over the toast, while focus is inside it and while it is not visible.
- At most `max_visible` toasts show at once (default 3); the rest wait in order and are not counting down.
- The newest toast is nearest the screen edge.
- Activating a toast's action emits `action_triggered` and dismisses the toast. An InfoBar's action only emits.

## Tokens
`ThemeSnapshot.control("info_bar")` and `control("toast")`: surface, border, the four tone colours, radius, border
width, padding, gap and icon size; tint opacities for InfoBar; width, edge margin and stack gap for Toast.

## API
```python
bar = InfoBar(title, parent=None, *, message="", tone="info", action="", closable=True)
bar.set_title / set_message / set_tone / set_action / set_closable   (with matching getters)
bar.dismiss()
signals: action_triggered(), dismissed()

toaster = Toaster(host, *, position="bottom-end", max_visible=3, duration_ms=5000)
toast = toaster.show_toast(title, *, message="", tone="info", action="", duration_ms=None)
toast.dismiss();  toaster.clear();  toaster.visible_toasts();  toaster.waiting_count()
signals on Toast: action_triggered(), dismissed()
```
`position`: `top-start`, `top`, `top-end`, `bottom-start`, `bottom`, `bottom-end`. An empty title raises
`ValueError`. All use is on the GUI thread.

## Keyboard and screen reader
- The action and close button are ordinary tab stops. Escape dismisses a toast that contains focus, and a closable
  InfoBar that contains focus.
- Nothing takes focus on appearing. If focus is inside a notice when it goes away, focus returns to where it was
  before.
- Each notice is announced when it appears, with its tone, title and message. `danger` is assertive, the rest polite.
  A waiting toast is announced when it is shown, not when it is queued.

## Layout and text
Title and message wrap and are plain text. Right-to-left mirrors the anatomy and the start/end positions. A toast is
no wider than its host minus the edge margins.

## Motion
A toast fades in over the theme's normal duration; with reduced motion it appears at once. The auto-dismiss duration
is reading time, not motion, and reduced motion does not change it.

## Gallery page
"Notifications": all four tones as InfoBars, and buttons that raise each kind of toast.

## Tests
Tone, action and dismissal behaviour; queueing and promotion; sticky rules; pause on hover, focus and hide; placement
for each position, RTL and host resize; focus return; announcement text and politeness; contrast in every preset.

## Open questions
None.
