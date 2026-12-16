# Notes for AI coding agents

VGForma UI is a PySide6 component library. Read `docs/ROADMAP.md` (what to build next) and
`docs/SPECIFICATION.md` (the long-term reference) before adding components.

## Before editing VGForma UI

Read this file, [maintenance rules](.agents/rules/maintenance.md) and each applicable skill below.
If your tool has no skill loader, open the linked Markdown directly. Paths inside the skills
are relative to this repository root. For overlapping work, apply all relevant skills.

| Work | Read |
|---|---|
| Widgets, layouts, icons, interactions, motion or gallery examples | [Component skill](.agents/skills/vgforma-components/SKILL.md) |
| Colours, tokens, QSS, presets, theme transitions or Windows backdrops | [Theme skill](.agents/skills/vgforma-themes/SKILL.md) |
| Providers, lists, models, delegates, selection or large data | [Data skill](.agents/skills/vgforma-data/SKILL.md) |
| Tests, debugging, packaging and verification of any code change | [Verification skill](.agents/skills/vgforma-verification/SKILL.md) |

Review the current working tree before editing. Preserve concurrent work. Read
[the roadmap](docs/ROADMAP.md) for priorities and [the specification](docs/SPECIFICATION.md)
for design details. The roadmap takes precedence where they disagree. Confirm implemented
behavior in the source and tests before describing it as shipped.

For customization and public extension points, read the [flexibility study](docs/FLEXIBILITY_STUDY.md)
and [current customization guide](docs/CUSTOMIZATION.md). Keep schema 1 themes compatible.

Before finishing, check whether the change affects the rules or skills and update the affected
guidance in the same change when needed.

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
