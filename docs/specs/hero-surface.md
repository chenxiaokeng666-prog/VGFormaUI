# HeroSurface

Issue: 4.38 · Status: agreed · Spec written at commit: 8888649

## Purpose
The large panel on a start screen: a headline with one word in the accent colour and the main action under it, on a
soft gradient. the catalog app's "Search your designs" screen. One per screen; for ordinary grouping use `Card`.

## Qt base
`QFrame` that paints its own background and holds a centred column.

## Anatomy
```
.------------------------------------.
|          (soft accent glow)        |
|        Search your designs         |   title, "designs" in the accent colour
|   [ (o) Describe it...   Search ]  |   body: any widgets
'------------------------------------'
```

## Variants and sizes
`content_width` caps the width of the centred column (default 760). The surface fills whatever it is given.

## States
None. It is not interactive. In high contrast the gradient and glow are off and the background is flat.

## Tokens
`ThemeSnapshot.control("hero_surface")`: background, background end, glow, accent text, border; radius, border width,
padding, gap, glow opacity.

## API
```python
HeroSurface(*body, parent=None, title="", accent="", content_width=760, style=None, look=None)

hero.title() / accent()
hero.set_title(text, accent="")      # accent must occur in text
hero.add(widget)
```
- `title` and `accent` are plain text and are escaped before the accent colour is applied, so a title from user data
  cannot inject markup.
- `ValueError` if `accent` is not in `title`, or `content_width` is below 1.

## Keyboard
Nothing of its own.

## Screen reader
The title is read as its plain text, without markup.

## Motion
None.

## Layout and text
The column is centred on both axes. The title wraps.

## Gallery page
Examples > Search screen.

## Tests
Title and accent, escaping, validation, accessible name, content width, gradient present and absent in high contrast,
theme change, styling.

## Open questions
None.
