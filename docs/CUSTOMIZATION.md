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
