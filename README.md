# VGForma UI

[![CI](https://github.com/paamsteps/VGFormaUI/actions/workflows/ci.yml/badge.svg)](https://github.com/paamsteps/VGFormaUI/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![PySide6](https://img.shields.io/badge/PySide6-6.8%2B-41CD52.svg)](https://doc.qt.io/qtforpython-6/)

A modern, customizable, **MIT-licensed** desktop UI component library for **Python 3.11+** and **PySide6 (Qt 6)** — featuring design tokens, adaptive layouts, animations, accessibility, and Windows 11-inspired experiences.

**MIT-licensed — free for commercial and open-source apps.** Built 100% clean-room (no GPL/copyleft code).

| Light Mode | Dark Mode |
|---|---|
| ![VGForma UI Light](https://raw.githubusercontent.com/paamsteps/VGFormaUI/main/docs/assets/gallery-light.png) | ![VGForma UI Dark](https://raw.githubusercontent.com/paamsteps/VGFormaUI/main/docs/assets/gallery-dark.png) |

## Quick Start

```bash
pip install vgforma-ui   # or: pip install -e ".[dev]"
vgforma-gallery          # launch the interactive component gallery
```

```python
import sys
from PySide6.QtWidgets import QApplication, QMainWindow
from vgforma_ui import Button, Card, Text, ThemeManager

app = QApplication(sys.argv)
ThemeManager.install(app, preset="mist", mode="system")

win = QMainWindow()
win.setWindowTitle("Hello VGForma UI")
win.setCentralWidget(
    Card(
        Text("Welcome to VGForma UI", variant="title"),
        Text("Token-driven PySide6 components under MIT.", variant="muted"),
        Button("Get Started", variant="primary"),
    )
)
win.resize(460, 240)
win.show()
sys.exit(app.exec())
```

- **Documentation**: [docs/index.md](docs/index.md) · **Customization**: [docs/CUSTOMIZATION.md](docs/CUSTOMIZATION.md)
- **Roadmap**: [docs/ROADMAP.md](docs/ROADMAP.md) · **Contributing**: [CONTRIBUTING.md](CONTRIBUTING.md) · **Security**: [SECURITY.md](SECURITY.md)

## Available in this checkout

| Area | Shipped |
|---|---|
| Theme | `ThemeManager`: presets **Minimal**, **Enterprise** and **Mist**, light / dark / system mode, validated JSON themes with `extends` and `@alias` colours, overrides, reduced motion, WCAG contrast checks |
| Components | `Button` (6 built-in variants, 3 sizes, busy state), `TextInput`, `FormField`, `Text`, `Card`, `Separator` |
| Controls | `Switch`, `Slider`, `ComboBox`, `Checkbox`, `RadioGroup`, `Tooltip`, `SettingsExpander`, `AccentPicker` |
| Feedback | `ProgressBar`, `LoadingOverlay` |
| Navigation | `NavigationView`, `Icon`, `IconButton`, `themed_icon` |
| Layout | `Row`, `Column`, `FlowLayout`, `Page`, `Spacer`, `Gap` |
| Data | `VirtualList`, `LazyListModel`, `ListProvider`, `SequenceProvider` |

Use `VirtualList(provider, item_template="detailed")` with `DetailedListItem` and `ItemBadge` for rows
with thumbnail or icon, detail text and status labels. See the [detailed list spec](docs/specs/virtual-list-templates.md).

Use `CompareViewer.set_items(reference, candidate)` with two `ViewerItem` records for side-by-side
inspection. Both panes share zoom and pan by default. See the [comparison spec](docs/specs/compare-viewer.md).
| Tools | Component gallery: `python -m vgforma_ui.gallery` |

## Progress and busy panels

Use `ProgressBar(label="Export progress", show_text=True)` with Qt's `setRange` and `setValue`.
Choose `size="sm"`, `"md"` or `"lg"` to set rail thickness. Values appear beside the rail in a stable
column. When stacking bars that use custom formats, pass the same `value_sample` to each bar with
the widest expected formatted value.
Set the range to `(0, 0)` for indeterminate progress. Reduced motion keeps the busy indicator still
and applies determinate values immediately.

Add `LoadingOverlay(content_widget, icon="download")` to a layout in place of the content widget.
The icon is optional. The overlay blocks panel input immediately and appears after 180 ms by default.
Pass `show_delay_ms=0` to show it immediately. Once visible, the overlay stays up for at least
300 ms by default. Pass `minimum_visible_ms=0` to dismiss as soon as the task finishes.
Schema 2 themes can set these timings for overlays that use the constructor defaults.
On the GUI thread, call
`begin("Exporting files", cancellable=True, steps=("Prepare", "Write"))` and report counts with
`set_progress(done, maximum=total)`. Use `set_step(2, detail="Writing files")` for named steps, or
`set_message(title, detail=detail)` for tasks with free-form status. Connect `cancel_requested` to request
cancellation and call `finish()` after the job completes, fails or acknowledges that request.
Use the **Progress** gallery page to try the interaction.

## Customization (M1 preview)

The [customization guide](docs/CUSTOMIZATION.md) covers opt-in theme schema 2, named
variants, ButtonAppearance, density, scoped app recipes and icon sets. Schema 1 remains
supported. Open **Customize** in the gallery to try SettingsCard, SettingsRow and input actions.

## Icons and navigation

```python
from vgforma_ui import NavigationView, Text, IconButton, themed_icon
from PySide6.QtGui import QAction

nav = NavigationView(title="Library")
nav.add_section("Browse")
nav.add_page("home", "Home", Text("Your library"), icon="home")
nav.add_page("settings", "Settings", Text("Preferences"), icon="sliders", footer=True)
nav.navigate("home")
nav.set_compact(False)

search = QAction(themed_icon("search"), "Find", nav)
search.setShortcut("Ctrl+F")
button = IconButton(search, "Find in library")
nav.add_footer(button)
```

`ICONS` lists available names. Pass a name, QIcon or icon-bearing QAction to IconButton.
For shared actions configure checked and enabled state on the action. Use `Icon("info")`
for a decorative symbol. For icons beside primary button text use
`themed_icon("add", role="accent_text")`. Add pages through `add_page` and use stable
keys with `navigate`. Pinned routes remain available in compact mode. Additional footer
widgets are visible only when expanded.

## Appearance (unreleased)

The optional JSON field `control_style` accepts `"standard"` (the default) and `"subtle"`
(the navigation and secondary button treatment used by Mist). A child inherits its parent's
choice unless it specifies its own. The gallery shows the resolved mode in System mode.

The gallery starts on Appearance using the Mist preset. The library default remains Minimal.
Use the public ComboBox for themed single selection with standard Qt item data and signals.

```python
from vgforma_ui import ComboBox, ThemeManager, set_window_mica

theme = ThemeManager.install(app, preset="mist", mode="system")
choice = ComboBox("Display layout", ["Duplicate", "Extend"], parent=window)
choice.setCurrentIndex(1)
accepted = set_window_mica(window, dark=theme.snapshot.is_dark)
```

Call the optional backdrop helper on a top-level QWidget in the GUI thread. It requests the
Windows 11 main-window material on build 22621 or newer. Reapply on mode or native handle
changes and pass `enabled=False` to request a solid frame. The return value indicates DWM
acceptance. Windows controls visibility according to system settings. The helper leaves the
Qt client area, cards and popup opaque, preserves native window controls and changes no
system preferences. Other platforms return False. The gallery's display preview is local only.

### Expandable settings and accent colours

```python
from vgforma_ui import AccentPicker, SettingsExpander

picker = AccentPicker(accent=theme.accent)
picker.accent_changed.connect(theme.set_accent)
section = SettingsExpander("Accent colour", picker, expanded=True)
```

Use `section.set_expanded(False)` to collapse. Closing a section returns focus from a child
to the header. The animation respects reduced motion. Use arrow keys, Home or End to select
a colour. The `ACCENTS` tuple lists the 16 names. Each has a light and dark version.
`theme.set_accent("jade")` temporarily takes precedence over the preset and application
accent roles. `theme.set_accent(None)` restores those roles without losing other overrides.
Call `picker.set_accent(theme.accent)` to reflect external changes without emitting a new action.

## Interactive controls (unreleased)

The **Choices** gallery page demonstrates checkbox states, exclusive choices and keyboard help.
Use `Checkbox("Select all", tristate=True)` with Qt's `checkStateChanged` signal when mixed state
matters. Create a `RadioGroup("View", [("grid", "Grid"), ("list", "List")])` and connect
`selection_changed` to receive the selected key. Attach `Tooltip(widget, "Helpful detail")`
for optional help on hover or keyboard focus. Give the widget its own accessible name.

Use `Switch("Show previews", checked=True)` from `vgforma_ui` for binary settings. Connect
`toggled(bool)` to apply the value immediately. Motion follows the theme's reduced-motion setting.

Use `Slider("Zoom", minimum=10, maximum=200, value=100, suffix="%")` for integer ranges.
Connect `valueChanged` for live feedback and `value_committed` for completed user edits.
Programmatic changes do not emit `value_committed`.

When the host replaces its entire application style sheet, call `theme.reapply_stylesheet()`
afterwards to restore the scoped rules without emitting a theme change.

## Quick start

```python
import sys
from PySide6.QtWidgets import QApplication, QMainWindow
from vgforma_ui import ThemeManager, Page, Column, Row, Card, Text, TextInput, Button

app = QApplication(sys.argv)
theme = ThemeManager.install(app, preset="minimal", mode="system")
theme.set_overrides({"color.accent": "#1D6F63"})

query = TextInput(placeholder="Search design codes", clearable=True)
search = Button("Search", variant="primary")
search.clicked.connect(lambda: print(query.text()))

window = QMainWindow()
window.setCentralWidget(Page(Column(
    Text("Design library", variant="title"),
    Card(Row(query, search, gap=2)),
    gap=4,
)))
window.resize(900, 600)
window.show()
sys.exit(app.exec())
```

## Rules the library keeps

- **The host owns the app.** `ThemeManager.install` attaches to your `QApplication`. It never creates one and never
  replaces your `QStyle` or palette.
- **Your style sheet is kept.** The library adds its rules to the app style sheet between markers, and they only
  match VGForma widgets (the `vgf` property). Plain Qt widgets are untouched.
- **Native Qt underneath.** `Button` is a `QPushButton`, `TextInput` a `QLineEdit`, `VirtualList` a `QListView`:
  every Qt method and signal still works.
- **Atomic themes.** A bad theme raises `ThemeError` with a JSON path, and the previous theme stays active.
- **No layout shift.** Focus rings, errors and busy states never resize or move a control.
- **Large data via model/view.** No widget per row.
- **Offline.** No network calls, telemetry or downloads.

## Development

```powershell
py -3.14 -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check src tests tools
.venv\Scripts\python -m vgforma_ui.gallery
```

Tested on Windows x64 with Python 3.14 and PySide6-Essentials 6.12. See the
[Windows verification guide](docs/VERIFICATION.md) for native gallery captures and the PyInstaller one-folder build.

## Licence

MIT for this library's own code (see [LICENSE](LICENSE)). Qt for Python keeps its own licence. If you bundle Qt,
see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
