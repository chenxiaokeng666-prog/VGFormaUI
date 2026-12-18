# Contributing to VGFormaUI

Thank you for your interest in contributing to **VGFormaUI**! We welcome bug fixes, new components, icons, themes, translations, accessibility improvements, and documentation.

## Clean-Room MIT Rule

VGFormaUI is licensed under the **MIT License** so it can be used freely in both open-source and commercial applications.

- **Never copy or adapt** code, QSS style sheets, tests, SVG icons, or assets from `PyQt-Fluent-Widgets` / `QFluentWidgets` (GPLv3) or any other GPL/copyleft project.
- All code, vector icons, and styles contributed here must be original work or compatibly licensed (with an entry in `THIRD_PARTY_NOTICES.md` if applicable).

## Developer Certificate of Origin (DCO)

Every commit must include a `Signed-off-by` line certifying that you have the right to submit the code under the MIT License:

```bash
git commit -s -m "feat(button): add subtle focus ring"
```

## Development Setup

```bash
git clone https://github.com/paamsteps/VGFormaUI.git
cd VGFormaUI
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

pip install -e ".[dev]"
```

Run the interactive gallery to preview components in light, dark, and high-contrast modes:

```bash
vgforma-gallery
```

Run lint and tests before opening a pull request:

```bash
ruff check src tests
pytest -q
```

On headless Linux/CI, run with the offscreen Qt platform:

```bash
QT_QPA_PLATFORM=offscreen pytest -q
```

## Definition of Done for Components

Please follow [AGENTS.md](AGENTS.md) and our checklists:

1. **Spec first**: Add a spec in `docs/specs/` using [docs/COMPONENT_SPEC_TEMPLATE.md](docs/COMPONENT_SPEC_TEMPLATE.md).
2. **Theme tokens**: Read colours, spacing, radii, and motion from `ThemeSnapshot.control(kind)` — never hardcode hex colours or pixel literals in components.
3. **Keyboard & Accessibility**: Ensure full keyboard navigation, accessible names/descriptions, and non-colour state indicators.
4. **Tests**: Add widget tests in `tests/widget/` covering states, keyboard navigation, RTL, and light/dark rendering.
5. **Gallery & Exports**: Export public symbols in `src/vgforma_ui/__init__.py`, add a gallery page showing all states, and add a line under `## Unreleased` in `CHANGELOG.md`.

## Good First Contributions

- Manual **Windows Narrator** and **150% / 200% DPI** verification reports
- New original SVG icons in `src/vgforma_ui/components/icons.py`
- New theme presets or accent palettes
- Translations using `tools/extract_translations.py`
- macOS and Linux visual/layout testing
