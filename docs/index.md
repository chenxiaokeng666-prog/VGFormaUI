# VGForma UI

A modern, customizable, **MIT-licensed** desktop UI component library for **Python 3.11+** and **PySide6 (Qt 6)**.

![VGForma UI Light](assets/gallery-light.png)
![VGForma UI Dark](assets/gallery-dark.png)

## Why VGForma UI?

- **MIT-licensed**: free for commercial and open-source desktop applications.
- **Design tokens & per-widget styling**: presets (`Minimal`, `Enterprise`, `Mist`, `High Contrast`), live system accent/dark mode, and Tailwind-like `style=` overrides.
- **Rich component set**: navigation, inputs, feedback, dialogs, virtualized lists/grids, data tables, trees, and image viewers.
- **Windows-first polish**: custom `TitleBar` with snap layouts, `TaskbarProgress`, `set_window_backdrop()` (Mica/Acrylic), `WindowState`, and `TrayHelper`.
- **Accessible by design**: keyboard-only focus rings, Narrator-ready accessible names, RTL mirroring, and `QLocale` + Qt `tr()` i18n support.

## Quick Start

```python
import sys
from PySide6.QtWidgets import QApplication, QMainWindow
from vgforma_ui import Button, Card, Column, Text, ThemeManager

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
win.resize(480, 260)
win.show()
sys.exit(app.exec())
```

Launch the interactive gallery to explore every component:

```bash
vgforma-gallery
```
