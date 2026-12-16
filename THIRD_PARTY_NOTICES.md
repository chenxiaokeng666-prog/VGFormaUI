# Third-party notices

VGForma UI's own code is MIT licensed (see `LICENSE`). That licence covers only the code in this repository. The
packages below keep their own licences.

| Dependency | Used for | Licence | Shipped in the wheel? |
|---|---|---|---|
| PySide6-Essentials / Shiboken6 (Qt for Python) | Rendering, events, widgets | LGPL-3.0-only or GPL-2.0/3.0, or Qt commercial | No, installed separately |

Applications that bundle Qt (PyInstaller, Nuitka, an installer) must meet Qt's licence terms themselves. With the
LGPL route that means shipping the notices, saying where to get the Qt source, and letting users replace the Qt
libraries. The MIT licence on this library does not change any of that.

## VGForma icon artwork

The 24 line symbols in `src/vgforma_ui/components/icons.py` were drawn for this library
and are covered by the repository MIT licence. QtSvg from PySide6-Essentials renders them.
No external icon pack or font is bundled.

## Policy

- Do not copy code, style sheets, tests, images or icons from PyQt-Fluent-Widgets / QFluentWidgets (GPLv3) or any
  other library unless its licence allows it and it is recorded here.
- Add every new runtime dependency, icon set or font to this table, with its licence, before merging it.
- Keep GPL-only Qt modules out of the core.
