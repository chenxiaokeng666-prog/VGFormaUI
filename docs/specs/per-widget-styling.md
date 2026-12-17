# Per-widget styling

Status: agreed with the owner · Spec written at commit: 8741862 · Roadmap: "Styling system", stages 1 to 3 and 5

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
save = Button("Save", style={"background": "#7C3AED", "radius": 999})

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

| Key | Value | Card | ProgressRing | Button |
|---|---|:---:|:---:|:---:|
| `background` | colour | yes | | yes |
| `foreground` | colour | yes | yes | yes |
| `border` | colour | yes | | yes |
| `border_width` | size | yes | | yes |
| `radius` | size | yes | | yes |
| `padding` | size | yes | | yes |
| `gap` | size | yes | | |
| `font_size` | size | | yes | yes |

Own keys: ProgressRing has `fill`, `rail`, `diameter`, `thickness`.
States: Card has `hover` and `disabled`. ProgressRing has `disabled`. Button has `hover`, `pressed`, `checked`, `focus`
and `disabled`. Card's `foreground` has one value for all states.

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
- Card: `background` derives the colour of `Text` inside it. The theme's text colour stays if it has 4.5:1 contrast on
  the new background, otherwise text is black or white. `foreground` sets it directly. Muted and caption text are a
  softer shade of it; error text keeps the theme's colour. Without a `states.hover`, hovering shows the widget's own
  background.
- Button: `background` derives `foreground`, the border, and the hover, pressed and checked fills, including when the
  theme defines its own hover or pressed for that variant. An opaque fill is shaded; a translucent one gets more opaque.
  The disabled look stays the theme's unless `states.disabled` is given.

## Button specifics
- `radius` is capped at half the button's height, so `999` is a pill. Qt draws square corners beyond that.
- A named icon takes the resting and disabled text colours. A QIcon the app supplied is not recoloured.
- The loading spinner takes the text colour.
- With `border_width` or `padding` set, the focus ring takes its extra width out of the padding.

## Every other component
Card, Button and ProgressRing are described above. The rest take the same `style=` and `look=`, with these keys.
`ConfirmDialog` is styled as `ContentDialog`. A toast takes them through `Toaster.show_toast(..., style=, look=)`.

| Component | Colours | Sizes | States |
|---|---|---|---|
| AccentPicker | `border` | `radius`, `gap`, `size` | - |
| Badge | `fill`, `foreground` | `radius`, `padding`, `gap`, `font_size` | disabled (background, foreground) |
| Checkbox | `background`, `border`, `fill`, `foreground` | `radius`, `border_width`, `padding`, `gap` | hover (background, fill); pressed (background, fill); focus (border); disabled (background, border, foreground) |
| ComboBox | `background`, `foreground`, `border`, `fill` | `radius`, `border_width`, `padding`, `gap`, `font_size` | hover (background); focus (border); disabled (background, foreground, border) |
| ContentDialog | `background`, `border` | `radius`, `border_width`, `padding`, `gap` | - |
| EmptyState | `fill` | `padding`, `gap` | - |
| Icon | `foreground` | `size` | disabled (foreground) |
| IconButton | `background`, `foreground` | `radius`, `size` | hover (background); pressed (background); checked (background, border); focus (border); disabled (background, foreground) |
| InfoBar | `background`, `fill` | `radius`, `border_width`, `padding`, `gap` | - |
| LinkButton | `foreground` | `radius`, `padding`, `gap`, `font_size` | hover (foreground); pressed (foreground); focus (border); disabled (foreground) |
| LoadingOverlay | `background`, `border`, `fill`, `foreground` | `radius`, `border_width`, `padding`, `gap` | - |
| Menu | `background`, `foreground`, `border`, `fill` | `radius`, `border_width` | hover (background, foreground); disabled (foreground) |
| NavigationView | `background`, `foreground`, `fill` | `radius`, `font_size`, `gap` | hover (background); checked (background, foreground); focus (border); disabled (foreground) |
| ProgressBar | `fill`, `rail`, `foreground` | `radius`, `thickness` | disabled (fill, rail, foreground) |
| RadioGroup | `background`, `border`, `fill`, `foreground` | `border_width`, `padding`, `gap` | hover (background, fill); pressed (background, fill); focus (border); disabled (background, border, foreground) |
| DropZone | `background`, `border`, `fill` (icon and drag highlight) | `radius`, `border_width`, `padding`, `gap` | hover (border); disabled (background, border) |
| ScrollArea (its own scrollbars) | `background` (track), `fill` (handle) | `radius`, `thickness` | hover (fill); pressed (fill); focus (border, the ring) |
| HeroSurface | `background`, `border`, `fill` (glow and accent word) | `radius`, `border_width`, `padding`, `gap` | none |
| Avatar | `background`, `foreground` | `radius` (rounded shape) | none |
| UserCard | `background`, `border`, `foreground` | `radius`, `border_width`, `padding`, `gap`, `font_size` | hover (background); focus (border); disabled (foreground) |
| NavigationRail | `background`, `foreground`, `fill` | `radius`, `gap`, `padding` | hover (background); checked (background, foreground); focus (border); disabled (foreground) |
| SearchBox | `background`, `foreground`, `border` | `radius`, `border_width`, `gap`, `font_size` | hover (border); focus (border); disabled (background, foreground, border) |
| SegmentedControl | `background`, `border`, `fill`, `foreground` | `radius`, `border_width`, `padding`, `gap`, `font_size` | hover (background, foreground); focus (border); disabled (background, foreground) |
| Separator | `fill` | `thickness` | - |
| SettingsExpander | `background`, `border`, `foreground` | `radius`, `border_width`, `font_size` | hover (background); focus (border); disabled (foreground) |
| SettingsSection | `background`, `border`, `fill` | `radius`, `border_width`, `padding`, `gap` | - |
| Slider | `fill`, `rail`, `thumb`, `border`, `foreground` | `thickness` | hover (fill); pressed (fill); focus (border); disabled (fill) |
| StatusBar | `background`, `border`, `foreground` | `font_size`, `padding`, `gap` | disabled (foreground) |
| Switch | `background`, `border`, `fill`, `foreground`, `thumb` | `border_width`, `padding`, `gap` | hover (background, fill); pressed (background, fill); focus (border); disabled (background, border, foreground) |
| Text | `foreground` | `font_size` | - |
| TextArea, PasswordInput | `background`, `foreground`, `border` | `radius`, `border_width`, `padding`, `font_size` | hover (border); focus (border); disabled (background, foreground, border) |
| TextInput | `background`, `foreground`, `border` | `radius`, `border_width`, `padding`, `font_size` | hover (border); focus (border); disabled (background, foreground, border) |
| TitleBar | `background`, `border`, `foreground` | `font_size`, `padding`, `gap` | hover (background); pressed (background) |
| Toast | `background`, `border`, `fill` | `radius`, `border_width`, `padding`, `gap` | - |
| Tooltip | `background`, `foreground`, `border` | `radius`, `border_width`, `font_size`, `padding` | - |
| VirtualList | `background`, `foreground`, `border`, `fill` | `radius`, `border_width` | hover (background); focus (border) |

- `fill` is the component's accent: a checked switch, a slider's filled track, the selected tab. Its hover, pressed
  and readable on-colours are derived from it.
- `radius` is capped at half the height on TextInput, ComboBox, SegmentedControl and IconButton, so `999` is a pill.
- On a Card (or another surface) with a dark `background`, the labels of Checkbox, Switch and RadioGroup follow its
  text colour, like `Text` does. Their own `foreground` wins.

Not styleable, on purpose: `Row`, `Column`, `Page`, `Spacer` and `Gap` draw nothing; `FormField` is a layout of parts
that are styled themselves; `SettingsRow` is drawn by its `SettingsSection` and `StatusItem` by its `StatusBar`.

### Adding a component
Add a `Spec` to `components/_styleable.py` that maps style keys to the component's tokens, decorate the class with
`@styleable`, and read tokens with `tokens(self, kind)` where it would read `theme.control(kind)`.
`test_styleable_components.py` fails if a public widget has neither styling nor an `EXEMPT` entry.

## Looks and area styles
```python
theme.register_look("brand", {
    "Button": {"background": "#0F766E", "radius": 999},
    "Card":   {"border": "#0F766E", "radius": 16},
})
Button("Save", look="brand")
Button("Delete", look="brand", style={"background": "#B91C1C"})   # the look, with one thing changed
button.set_look(None)

set_area_style(toolbar, {"Button": {"radius": 999}})   # every Button inside toolbar
set_area_style(sidebar, "brand")                        # or a registered look, for everything it styles
set_area_style(sidebar, None)
```

A look or area style is a mapping from component name to the same value `style=` takes. It is validated whole when
it is registered or set, so a typo changes nothing.

Layers, weakest first: theme, outer area, inner area, `look=`, `style=`. They combine key by key. When a stronger
layer sets a resting colour, the weaker layers' state colours for that key are dropped, and so are the colours they
gave for anything derived from it: a look's navy hover does not survive `style={"background": "red"}`.

- `register_look(name, styles, replace=True)` updates widgets already using the look. `unregister_look` returns them
  to the theme. Looks belong to the installed ThemeManager.
- `look=` must name a registered look that has an entry for that component.
- An area styles its descendants, not the container itself, and stops at windows: a dialog opened from inside an area
  is not styled by it. A widget picks up its areas when it is created, shown or reparented, and when an area changes.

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
unique to that Card. A styled Button keeps Qt's renderer and gets a style sheet under a selector unique to it
(`components/_button_style.py`); because a widget's sheet beats the application's state rules, every state a colour
would mask is written too. `Text` asks its nearest Card ancestor for a text colour when shown or reparented, and a Card
pushes to the Text inside it when its overrides or the theme change. An unstyled widget takes none of these paths.

## Later stages
- Shadows, transitions and whole-widget opacity, as their own step: they raise clipping questions, and Qt allows one
  graphics effect per widget, which anything that already fades is using.
- Gradients as override values, looks defined in theme files, looks that change with width, and the other components.

## Tests
`tests/widget/test_per_widget_styling.py`, `test_per_widget_styling_button.py` and `test_looks_and_areas.py`.
Gallery page: Styling.
