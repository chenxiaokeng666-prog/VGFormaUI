# Component spec template

Fill this in **before** writing code for a new component, or before a large change to an existing one. Save it
as `docs/specs/<component>.md` (for example `docs/specs/menu.md`) and link it from the component's issue in
[the issue list](ISSUES.md). Keep it short: a page is enough. When the code is finished, update the spec so it
describes what was built.

The spec is reviewed before coding starts; the [design review checklist](DESIGN_REVIEW_CHECKLIST.md) is run
before the component is marked Done. API shape follows the [API guidelines](API_GUIDELINES.md).

---

~~~~markdown
# <ComponentName>

Issue: <ID from ISSUES.md> · Status: draft | agreed | built · Spec written at commit: <hash>

## Purpose
One or two sentences: what problem it solves and where Catalog app (or another app) uses it.
When NOT to use it, and which component to use instead.

## Qt base
The Qt class it subclasses and why. Which inherited methods and signals keep their Qt meaning.

## Anatomy
The visible parts, named (for example: container, leading icon, label, trailing action, focus ring).
A rough sketch is welcome (ASCII or an image in docs/specs/img/).

## Variants and sizes
- Variants (if any): ...
- Sizes: sm / md / lg, or why it has only one
- Behaviour in compact, normal and comfortable density

## States
For each: what changes visually, with the non-colour cue.
| State | Visual change | Non-colour cue |
|---|---|---|
| rest | | |
| hover | | |
| pressed | | |
| focus (keyboard) | | |
| selected / checked | | |
| disabled | | |
| error / busy / read-only (if any) | | |

No state may change the component's size.

## Tokens
New entries for `theme/controls.py`, each mapped to a semantic role or metric:
| Token | Default from | Notes |
|---|---|---|
| background | surface | |
| radius | radius.md | |
| ... | | |
Fixed defaults that don't come from a theme metric, and why.

## API
```python
ComponentName(<defining args>, parent=None, *, <options>)
```
- Methods (getter/setter pairs, begin/finish pairs)
- State signals (`*_changed`) and user-action signals, with their argument types
- Errors raised for invalid input or wrong state

## Keyboard
Every key it handles (Tab, Shift+Tab, arrows, Enter, Space, Escape, Home/End, shortcuts) and what each does.
Where focus goes when it opens, closes or is removed.

## Screen reader
Accessible role, name, value and description. What is announced on change, and how often (no announcing
every tick of a live count).

## Motion
What animates, duration token, easing, and the reduced-motion behaviour (instant, but state still readable).

## Layout and text
Behaviour with long labels, translated text (about 40% longer), right-to-left, narrow widths and 150% / 200%
scaling. Minimum and preferred size.

## Gallery page
The states and variants the gallery page shows.

## Tests
The behaviours the widget tests cover, including the edge cases above.

## Open questions
Decisions for the owner before or during coding.
~~~~
