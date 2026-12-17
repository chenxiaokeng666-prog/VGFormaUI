# Per-widget styling

Status: agreed with the owner · Spec written at commit: 8741862 · Roadmap: "Styling system", stage 1

## Purpose
A theme restyles every widget of a kind. This lets an app restyle one widget, without subclassing it or writing QSS.

## API
```python
card = Card(style={
    "background": "#EDE9FE",
    "border": "#7C3AED",
    "radius": 22,
    "padding": "spacing.6",
    "states": {"hover": {"border": "#4C1D95"}},
    "modes": {"dark": {"background": "#2E1065", "states": {"hover": {"border": "#DDD6FE"}}}},
})
ring = ProgressRing(style={"fill": "success", "diameter": 96, "thickness": 8})

card.set_style_overrides({"background": "accent/10"})   # replaces the previous overrides
card.set_style_overrides(None)                          # back to the theme
card.style_overrides()                                  # a copy of what was set
```

Qt already owns `style()` and `setStyle()`, so the methods are named `*_style_overrides`. The keyword is `style`.

## Shape
- Top level: keys that always apply.
- `states`: per-state colours. `hover`, `pressed`, `focus` and `disabled`, where the component has that state.
- `modes.dark`: anything the top level can hold, including `states`, applied over it in dark mode.

State blocks take colours only. Anything that changes geometry (padding, gap, radius, border width, font size) is
rejected there, so a control never moves while the user interacts with it.

Theme files are unaffected. Their flat `hover` and `pressed` component fields keep working.

## One vocabulary
A key means the same thing on every component that has it. A component rejects keys it does not draw.

| Key | Value | Card | ProgressRing | Button (next stage) |
|---|---|:---:|:---:|:---:|
| `background` | colour | yes | | yes |
| `foreground` | colour | | yes | yes |
| `border` | colour | yes | | yes |
| `border_width` | size | yes | | yes |
| `radius` | size | yes | | yes |
| `padding` | size | yes | | yes |
| `gap` | size | yes | | |
| `font_size` | size | | yes | yes |

Own keys: ProgressRing has `fill`, `rail`, `diameter`, `thickness`.
States: Card has `hover` and `disabled`. ProgressRing has `disabled`.

## Values
| Kind | Accepted | Example |
|---|---|---|
| Colour | hex, opaque or translucent | `"#7C3AED"`, `"#7C3AED80"` |
| Colour | a theme colour name, which follows light and dark | `"accent"`, `"surface"` |
| Colour | a theme colour at a percentage opacity | `"accent/10"` |
| Colour | nothing | `"transparent"` |
| Size | logical pixels | `12` |
| Size | a theme scale step, which follows the theme and density | `"radius.lg"`, `"spacing.6"` |

## Precedence
From strongest: `modes.dark.states.<state>`, `states.<state>`, `modes.dark`, top level, the theme's component tokens,
the preset. Only keys that are set change.

### Derived colours
A theme may already define a hover colour for a component whose background a widget then overrides. The theme's hover
was chosen for the theme's background, so it must not survive the override:

- When a widget overrides a colour that others are derived from, the derived colours are computed again from the
  widget's value, unless the widget supplies them itself.
- ProgressRing: `fill` derives `rail`.
- Card: has no derived colours. Without a `states.hover`, hovering shows the widget's own background.
- Button (next stage): `background` derives `foreground` and the hover and pressed fills, including when the theme
  defines its own hover or pressed for that variant.

## Rules
- Overrides are deep-copied on the way in and on the way out.
- A wrong key or value raises and leaves the previous overrides in place.
- Overrides survive theme, mode and density changes, and theme names in them are resolved again.
- Overrides touch that widget only. A Card's overrides do not reach Cards nested inside it.
- Clearing overrides restores rendering identical to a widget that never had any.
- In high contrast, whether from Windows or the preset, colour overrides are ignored and sizes still apply.
- A theme's Card gradient stays unless the widget overrides `background`.
- The library owns a styled Card's Qt style sheet. A style sheet the app set itself is left alone.

## Implementation
`components/_style.py` holds the vocabulary, validation, resolution and the shared surface painter. Each widget has a
`WidgetStyle`, which resolves its values once per theme snapshot and caches them; no theme snapshot is rebuilt. A
styled Card paints its own fill and border, and its style sheet only reserves the border width, under a selector
unique to that Card. An unstyled widget takes none of these paths.

## Later stages
- Button, as its own step. Before its renderer changes, verify mnemonics, default-button behaviour, right-to-left,
  focus, disabled and checked states, named icons and the loading spinner.
- Shadows, transitions and whole-widget opacity, as their own step: they raise clipping questions, and Qt allows one
  graphics effect per widget, which anything that already fades is using.
- Gradients as override values, named looks, area styles, looks that change with width, and the other components.

## Tests
`tests/widget/test_per_widget_styling.py`. Gallery page: Styling.
