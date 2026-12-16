# VGForma UI

A component library for Python desktop applications, built on PySide6 (Qt 6).

> **Status: 0.0.1, milestone M0 (foundation).** Private pre-release. The API will change. Only the components
> listed below exist. The full roadmap is in [docs/ROADMAP.md](docs/ROADMAP.md).

## What's in M0

| Area | Shipped |
|---|---|
| Theme | `ThemeManager`: presets **Minimal** and **Enterprise**, light / dark / system mode, validated JSON themes with `extends` and `@alias` colours, overrides, reduced motion, WCAG contrast checks |
| Components | `Button` (5 variants, 3 sizes, busy state), `TextInput`, `FormField`, `Text`, `Card`, `Separator` |
| Layout | `Row`, `Column`, `Page`, `Spacer`, `Gap` |
| Data | `VirtualList`, `LazyListModel`, `ListProvider`, `SequenceProvider` |
| Tools | Component gallery: `python -m vgforma_ui.gallery` |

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
.venv\Scripts\python -m ruff check src tests
.venv\Scripts\python -m vgforma_ui.gallery
```

Supported now: Windows x64, Python 3.14, PySide6-Essentials 6.12. Other versions and platforms aren't tested yet.

## Licence

MIT for this library's own code (see [LICENSE](LICENSE)). Qt for Python keeps its own licence. If you bundle Qt,
see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
