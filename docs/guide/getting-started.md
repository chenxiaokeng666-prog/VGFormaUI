# Getting Started

## Requirements

- **Python 3.11+**
- **PySide6-Essentials >= 6.8**

## Installation

```bash
pip install vgforma-ui
```

Or install from source for development:

```bash
git clone https://github.com/paamsteps/VGFormaUI.git
cd VGFormaUI
pip install -e ".[dev]"
```

## Explore the Gallery

```bash
vgforma-gallery
```

## First Application

Install `ThemeManager` once on your `QApplication` before constructing widgets:

```python
import sys
from PySide6.QtWidgets import QApplication, QMainWindow
from vgforma_ui import Column, NavigationView, Text, ThemeManager

app = QApplication(sys.argv)
ThemeManager.install(app, preset="mist", mode="system", follow_system_accent=True)

nav = NavigationView(title="Studio")
nav.add_page("home", "Home", Column(Text("Home", variant="title")), icon="home")
nav.add_page("settings", "Settings", Column(Text("Settings", variant="title")), icon="settings", footer=True)
nav.navigate("home")

win = QMainWindow()
win.setCentralWidget(nav)
win.resize(960, 640)
win.show()
sys.exit(app.exec())
```
