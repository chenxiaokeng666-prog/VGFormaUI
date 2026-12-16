# Notes for AI coding agents

VGForma UI is a PySide6 component library. Read `docs/ROADMAP.md` (what to build next) and
`docs/SPECIFICATION.md` (the long-term reference) before adding components.

## Commands

```powershell
.venv\Scripts\python -m pytest            # all tests (offscreen Qt)
.venv\Scripts\python -m ruff check src tests
.venv\Scripts\python -m vgforma_ui.gallery
.venv\Scripts\python -m build             # wheel + sdist into dist/
```

## Rules

- **Independent code only.** Never copy or adapt code, QSS, tests, icons or images from PyQt-Fluent-Widgets /
  QFluentWidgets (GPLv3) or any other library. No new runtime dependency without an entry in
  `THIRD_PARTY_NOTICES.md`.
- **No app code.** Nothing from VGLense, Vaultora or any other Paam Steps app goes in here, and the library never
  imports them.
- **Core never imports** `vgforma_ui.gallery`.
- **Tokens, not literals.** Colours, sizes, spacing and timings come from `current_theme()` / the style sheet
  builder in `styles/qss.py`. No hex codes or pixel values in components.
- **Native subclasses.** Subclass the matching Qt widget and keep its methods and signals. Use Qt signals; no
  custom event bus.
- **Scoped styling.** Mark widgets with `set_props(self, vgf="<kind>", ...)` and add rules for that kind to
  `build_stylesheet`. Never call `QApplication.setStyleSheet`, `setStyle` or `setPalette` from a component.
- **No layout shift.** Focus, hover, error and busy states must not change a control's size.
- **Accessibility.** Every interactive component is keyboard reachable, has an accessible name, and never shows
  state by colour alone.
- **GUI thread only** for widgets and models. Large data goes through model/view, never one widget per row.
- **Definition of done** for a component: tests in `tests/widget`, a gallery page showing all its states, an export
  in `__init__.py`, a CHANGELOG line, and light and dark checked.
- Don't build many shallow components at once. Finish one properly, then the next.
