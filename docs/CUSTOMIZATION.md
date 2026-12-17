# Customizing VGForma UI

Open **Customize** in the gallery to compare densities, button tones, input actions and settings rows.
These APIs are experimental. Existing schema 1 documents keep their original defaults.

## Try a schema 2 theme

```json
{
  "schema_version": 2,
  "id": "studio",
  "extends": "mist",
  "density": "normal",
  "easing": "OutCubic",
  "typography": {"family": "Segoe UI", "button_weight": 600},
  "extra": {
    "brand": "#4059AA",
    "brand_gradient": ["@surface", "@elevated"]
  },
  "components": {
    "button": {
      "primary": {"background": "@extra.brand", "foreground": "#FFFFFF", "radius": 10},
      "success": {"background": "#007347", "foreground": "#FFFFFF", "hover": "#006940"}
    },
    "card": {"raised": "@extra.brand_gradient", "radius": 12},
    "input": {"border": "@control_border", "radius": 6}
  }
}
```

Save the JSON as `studio.json` and load it after creating QApplication.

```python
from pathlib import Path
from vgforma_ui import Button, ButtonAppearance, Card, ThemeManager
from vgforma_ui.theme.schema import parse_document

doc = parse_document(Path("studio.json").read_bytes())
theme = ThemeManager.install(app, theme=doc, host_overrides=True)
approve = Button("Approve", variant="success")
review = Button("Review", variant="soft", tone="warning", shape="pill")
save = Button("Save", appearance=ButtonAppearance(radius=8, padding=18, font_weight=700))
panel = Card(approve, review, save, elevation="raised")
```

The primary background affects buttons alone. Semantic roles such as accent still control other widgets.
When switching to a theme without a custom variant, existing buttons temporarily use secondary styling.
Restoring the custom theme restores their requested variant. Creating a button with an unknown variant
raises ValueError.

## Resolution and scope

- Parents resolve before children. Host token overrides and the active named accent are applied
  before component aliases resolve. Use `@accent` for a semantic role or `@extra.brand` for an
  application colour. Extra tokens accept hex colours, semantic aliases and lists of 2–8 colour
  stops. Card backgrounds can consume gradients. The snapshot exposes read-only mappings at
  `theme.snapshot.extra` and `theme.snapshot.components["button.primary"]`.
- The default application stylesheet order remains host then library. Pass
  `host_overrides=True` to put host rules last for equal specificity. Qt selector specificity
  still applies. Call `theme.reapply_stylesheet()` after replacing the entire application QSS.
  ButtonAppearance uses widget-local QSS. Replacing the widget sheet transfers control to the caller.
- For buttons, choose background, foreground, border, hover, pressed and radius. Input supports
  background, foreground, border and radius. Card supports background, raised, border and radius.
  Raised uses a separate surface colour or gradient. It creates no additional shadow effects.
  Check text and edge contrast in both modes when supplying custom colours.
- Primary and soft buttons accept accent, neutral, success, warning, danger and info tones.
  Explicit tones take precedence over variant colours. Shapes are rounded, square and pill.
- `theme.set_density("compact")` scales height and spacing together. Normal uses the original
  metrics. Comfortable increases them. Pass None to restore the theme setting. Font sizes remain
  independent. Easing options for Switch and SettingsExpander are Linear, OutCubic, InOutCubic and
  OutQuad. Reduced motion takes priority.

## Customize choice controls

Schema 2 supports `components.combo_box`, `components.checkbox`, `components.radio_group`
and `components.switch`. Their colors accept hex values and semantic or extra-color references.
Sizes use logical pixels. Omitted fields take their defaults from the current preset and density.

| Component | Fields to try |
|---|---|
| ComboBox | `background`, `border`, `radius`, `hover`, `popup_background`, `option_selected`, `option_radius` |
| Checkbox | `radius`, `indicator_size`, `gap`, `checked_background`, `checked_foreground`, `checked_hover` |
| RadioGroup | `title`, `group_padding`, `group_gap`, `indicator_size`, and the checkbox state colors |
| Switch | `width`, `height`, `thumb`, `active_thumb`, `checked_background`, `checked_hover`, `motion` |

ComboBox takes missing frame background, foreground, border and radius fields from
`components.input` where available. An explicit ComboBox field applies only to ComboBox.
Radio buttons keep their circular indicator. Reduced motion overrides the switch's motion duration.

Inspect resolved values with `theme.snapshot.control("combo_box")`. Its `colors` and `metrics`
mappings are read-only and list the supported fields with their current values.

Open the **Customize** page with the [choice-controls theme](examples/choice-controls.json) to
compare the four controls. The adjacent Input actions example keeps the inherited TextInput style.

```powershell
.venv\Scripts\python.exe tools\gallery_demo.py --theme docs\examples\choice-controls.json
```

## Customize feedback controls

Schema 2 also supports `components.slider`, `components.progress_bar` and `components.loading_overlay`.
The [feedback example theme](examples/feedback-controls.json) changes these controls while keeping the
rest of Mist as inherited. Browse **Sliders** and **Progress**, then start the simulated import to
see the overlay. Load the example with `tools/gallery_demo.py --theme docs/examples/feedback-controls.json`.

| Component | Fields to try |
|---|---|
| Slider | `rail`, `fill`, `hover`, `pressed`, `thumb_background`, `track_width`, `focus_width` |
| ProgressBar | `rail`, `fill`, `foreground`, `thickness_sm`, `thickness_md`, `thickness_lg`, `label_gap`, `fill_duration`, `busy_cycle_duration` |
| LoadingOverlay | `scrim`, `panel_background`, `panel_radius`, `panel_width`, `panel_padding`, `badge_background`, `badge_foreground`, `show_delay`, `minimum_visible` |

The progress rail derives from the current fill when omitted. Reduced motion overrides the progress
animation durations. LoadingOverlay keeps the inherited raised Card surface, including gradients,
when no `panel_background` is provided. Use a hex color with an alpha channel to set scrim opacity.

Overlay timings are milliseconds. Explicit constructor arguments take precedence over theme values.
Each task captures its timings at `begin()`, so switching themes affects the next task's timings.
The defaults remain 180 ms before showing and 300 ms minimum once shown.

## Customize navigation and help

Schema 2 supports `components.navigation_view` and `components.tooltip`. The
[navigation and help example](examples/navigation-help.json) shows both in the gallery. Open
**Choices** and hover or Tab to a checkbox. Use the sidebar button to try compact navigation.

| Component | Fields to try |
|---|---|
| NavigationView | `sidebar_background`, `sidebar_width`, `compact_width`, `route_gap`, `route_height`, `route_radius`, `hover`, `selected_background`, `selected_indicator`, `focus`, `icon` |
| Tooltip | `background`, `foreground`, `border`, `radius`, `horizontal_padding`, `vertical_padding`, `anchor_gap`, `maximum_width`, `delay` |

Navigation theme changes preserve route keys, selection and compact mode. Named route icons follow
the navigation icon color. A QIcon supplied by the app keeps its own artwork.

A tooltip's maximum width is in logical pixels and remains bounded by the active screen.
The default delay is 550 ms. An explicit `Tooltip(..., delay=...)` takes precedence.
An already pending tooltip uses the delay captured when it was scheduled.

```powershell
.venv\Scripts\python.exe tools\gallery_demo.py --theme docs\examples\navigation-help.json
```

## Customize settings controls and virtual lists

The [settings and list example](examples/settings-list.json) covers four more schema 2 groups.
Open the **Appearance**, **Icons**, and **Virtual list** pages to see their changes.

| Component | Fields to try |
|---|---|
| IconButton | `size`, `icon_size`, `radius`, `background`, `hover`, `checked`, `icon`, `disabled_icon` |
| SettingsExpander | `panel_background`, `panel_border`, `panel_radius`, `header_height`, `header_background`, `indicator`, `separator`, `motion` |
| AccentPicker | `size`, `radius`, `gap`, `focus`, `check_width`, `disabled_opacity` |
| VirtualList | `background`, `border`, `subtitle`, `row_height`, `row_radius`, `row_inset`, `hover`, `selected_background`, `focus` |

Library-named IconButton icons follow the component colors. App-supplied QAction and QIcon
artwork stay as provided. AccentPicker swatches keep their named accent colors and selected mark
contrast. A check width of zero uses a one-device-pixel line. `disabled_opacity` is a percentage. SettingsExpander inherits the Card background,
including gradients, when its own panel background is unset. Reduced motion takes priority over
the expander animation duration. VirtualList treats row height as a minimum and leaves room for the title and subtitle font metrics. Styling changes preserve
the model, loaded rows, and selection.

```powershell
.venv\Scripts\python.exe tools\gallery_demo.py --theme docs\examples\settings-list.json
```

## Customize text, dividers and standalone icons

The [base widget example](examples/text-dividers-icons.json) shows these settings on the
**Text**, **Icons**, and **Appearance** gallery pages.

| Component | Fields to try |
|---|---|
| Text | `display_size`, `title_weight`, `heading_foreground`, `caption_size`, `error_foreground` |
| Separator | `color` and `thickness` |
| Icon | `size`, `foreground`, `disabled_foreground` |

Text accepts size, weight and foreground overrides for each variant. Weight is an integer from
100 to 900. Qt resolves that weight against the font faces on the system. Specific colors from
a containing component, such as a loading title or navigation section label, still take precedence.

Separator thickness applies to both orientations. SettingsExpander keeps its own divider tokens.
The default Icon foreground comes from the icon group. An explicit `role` still selects the enabled
color, and action icons created by `themed_icon()` keep their own roles and dimensions.

```powershell
.venv\Scripts\python.exe tools\gallery_demo.py --theme docs\examples\text-dividers-icons.json
```

## Remaining token coverage

Button, TextInput and Card support the original schema 2 overrides. Their remaining defaults
still resolve through shared roles and metrics. FormField, SettingsRow, SettingsCard and the
layout primitives inherit the styling of their constituent controls and the shared spacing and density
scales.

## Register app extensions

```python
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QLabel
from vgforma_ui import IconButton, SettingsCard, TextInput, themed_icon

theme.register_recipe("tag", lambda t: {
    "color": t.color("accent"),
    "background-color": t.color("surface"),
    "padding": t.space(2),
    "border-radius": t.radius("sm"),
})
tag = QLabel("New")
tag.setProperty("vgf", "app-tag")

theme.register_icon_set("studio", {"mark": "M3 3L21 21M3 21L21 3"})
mark = IconButton("studio:mark", "Studio")
clear = QAction(themed_icon("close"), "Clear query", tag)
query = TextInput(prefix=themed_icon("search"), suffix=clear)
clear.triggered.connect(query.clear)
settings = SettingsCard("Search", query, icon="studio:mark", description="Filter by collection name")
```

Register recipes on the active manager. Keep builders pure and use the supplied snapshot.
Each builder returns a mapping for its own `app-<name>` kind. Accepted properties are color,
background-color, border-color (hex), padding, border-radius, border-width and font-size (whole
logical pixels). Use `replace=True` for intentional replacement or `unregister_recipe("tag")`
for removal. A failing builder prevents the pending theme transaction from publishing.

Register trusted, original or licensed SVG path data in a 24-unit view box. Supply the path commands
only. Names must be unique within the manager. The path character check does not validate geometry.
Existing icon objects keep their drawing after uninstallation. Registrations belong to the manager.
Record third-party asset sources and distribution terms before bundling.

For grouped options compose SettingsRow inside Card or SettingsExpander. TextInput prefix and suffix
accept QIcon or QAction. Parent actions to an object that outlives the input. Use a Row for arbitrary
neighbouring controls and Qt's setItemDelegate for custom VirtualList drawing.

## High contrast

`high-contrast` is a built-in preset with light and dark modes. Separately, while the operating system's
high-contrast mode is on, the theme manager replaces the theme's colours with the user's system colours and keeps its
metrics. Apps need no code for this. `manager.snapshot.high_contrast` says when it is active, for apps that paint
their own colours, and `manager.set_follow_system_contrast(False)` turns it off.

## Base controls, scrollbars and popups

Scrollbars in library views read the `scrollbar` group. The NavigationView sidebar has its own, slimmer scrollbar,
set in the `navigation_view` group, so each can change without the other:

```json
"components": {
  "scrollbar": {"thickness": 10},
  "navigation_view": {"scrollbar_thickness": 4, "scrollbar_handle": "#8A94A6"}
}
```

`components.button.<variant>` accepts the colours `background`, `foreground`, `border`, `border_bottom`, `hover`,
`hover_foreground`, `hover_border`, `pressed`, `pressed_foreground`, `pressed_border`, `focus`,
`checked_background`, `checked_foreground`, `disabled_background`, `disabled_foreground`, `disabled_border`, and the
metrics `radius`, `border_width`, `focus_width`, `font_weight`, `padding_<size>`, `font_size_<size>` and
`height_<size>` for `sm`, `md` and `lg`. A custom `foreground` or `border` carries into hover and pressed unless the
state field is set.

`input`, `card`, `scrollbar` and `popup` work like the other component groups. Their fields and defaults are listed
in `CONTROL_COLORS` and `CONTROL_METRICS` in `src/vgforma_ui/theme/controls.py`.

`typography.mono_family` sets the font for `Text(..., variant="code")`. Without it the stack is Cascadia Mono, Consolas.

