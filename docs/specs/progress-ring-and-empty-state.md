# ProgressRing and EmptyState

Issues: 4.12, 4.16 · Status: agreed · Spec written at commit: 07ffb46

## Purpose
- **ProgressRing** is progress where a bar does not fit: beside a label, in a card corner, in the middle of a panel.
  For a wide area use ProgressBar; to block a panel while work runs use LoadingOverlay.
- **EmptyState** fills the place where content would be, says why there is none and offers the way forward: no search
  results, no folders added yet, nothing left to review. A failure the user should know about is an InfoBar.

## Qt base
`ProgressRing` subclasses `ProgressBar`, so it is a native `QProgressBar`: the same `setRange` / `setValue`, the same
accessibility and the same motion rules. Only size and painting differ. `EmptyState` is a `QWidget` holding `Text` and
`Button` children.

## Anatomy
```
   ProgressRing          EmptyState
                             ( icon )
     .--.               No photos match
    ( 64 )         Try fewer words, or search all folders.
     '--'           [Clear filters]  [Search all folders]
```

## Variants and states
- ProgressRing: `size` `sm`, `md`, `lg`. Range `(0, 0)` is busy work and turns. A value fills clockwise from the top
  (anticlockwise in right-to-left). `show_text` draws the percentage inside when it fits, so in practice on `lg`.
  With reduced motion a busy ring is a still arc. Hidden or disabled rings run no animation.
- EmptyState: icon, message, action and secondary action are each optional. The action is primary and the secondary
  action is outline.

## Tokens
`ThemeSnapshot.control("progress_ring")`: rail, fill, text, disabled colours, diameter and thickness per size, motion
durations. `control("empty_state")`: icon colour, circle colour and opacity, circle and icon size, gaps, padding and
maximum text width.

## API
```python
ring = ProgressRing(parent=None, *, label="", size="md", show_text=False)
ring.setRange(0, 0)         # busy
ring.setValue(64)

empty = EmptyState(title, parent=None, *, message="", icon=None, action="", secondary_action="")
empty.set_title / set_message / set_icon_name / set_action / set_secondary_action   (with matching getters)
signals: action_triggered(), secondary_action_triggered()
```
An empty title or unknown icon name raises `ValueError`. An empty string removes a message or an action.

## Keyboard and screen reader
- ProgressRing is not focusable and is exposed as a progress bar. Give it a `label` that says what is loading.
- EmptyState's actions are ordinary tab stops. The icon is decoration. Title and message are announced politely when
  the empty state appears and when its title changes while it is showing, so "No photos match" is heard after a
  search returns nothing.

## Layout and text
EmptyState centres itself in the space it is given, and its text wraps at the token width or the available width,
whichever is smaller. Text is plain text.

## Gallery page
ProgressRing on the existing Progress page. A new "Empty states" page with three typical cases.

## Tests
Ring sizes, painted fill for known values, direction in RTL, animation start and stop rules, reduced motion, contrast
in every preset. EmptyState optional parts, signals, focus when a focused action is removed, centring, wrapping,
announcements and icon contrast in every preset.

## Open questions
None.
