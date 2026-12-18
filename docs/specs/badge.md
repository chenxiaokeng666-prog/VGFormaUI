# Badge

Issue: 4.15 · Status: built, manual checks open · Spec written at commit: 6cb25aa

## Purpose
A short label that marks something's state or count: "Trial", "Paused", "12", or "Online" with a dot. Catalog app uses
them for licence state, folder state and result counts. Not for anything clickable (Button or LinkButton) and not
for the window's status strip (StatusBar).

## Qt base
`QLabel`, so `text()` / `setText()` are Qt's. The library paints it.

## Anatomy
- `soft` and `solid`: a pill with the text centred. A one-character badge is a circle.
- `dot`: a small filled circle, then the text, with no pill.

## Variants and sizes
- Variants: `soft` (default, tinted fill), `solid` (tone fill, black or white text by contrast), `dot`.
- Tones: `neutral`, `accent`, `info`, `success`, `warning`, `danger`.
- One size; height follows the small font size plus spacing.

## States
Not interactive: no hover, pressed or focus. Disabled uses the disabled colours. Meaning is always carried by the
text, which is required to be visible; the tone colour only reinforces it.

## Tokens
`ThemeSnapshot.control("badge")`: one colour per tone, foreground, disabled colours; radius, height, padding, gap,
dot size, font size, font weight and `soft_opacity` (percent of the tone used for the soft fill).

## API
```python
Badge(text, parent=None, *, tone="neutral", variant="soft")
badge.tone() / set_tone(value)
badge.variant() / set_variant(value)
badge.set_count(count, *, maximum=99)   # shows "99+" above the maximum
```
- `ValueError` for empty text, an unknown tone or variant, a negative count or a maximum below 1; `TypeError` for a
  count that is not an integer.
- Hiding a badge at zero is the app's choice: call `setVisible`.

## Keyboard
None.

## Screen reader
Name is the text; description is the translated tone name. An app showing a bare count sets a fuller accessible name
("12 new results").

## Motion
None.

## Layout and text
One line, natural width, fixed height. Right-to-left puts the dot on the right.

## Gallery page
All tones in all three variants, counts including "99+", and disabled.

## Tests
Validation, counts, circle for one character, variant geometry, painted fills and dot, text contrast over presets and
accents, accessible description, disabled, right-to-left, theme change.

## Open questions
None.
