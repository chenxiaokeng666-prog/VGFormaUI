# VGForma UI roadmap

`SPECIFICATION.md` is the long-term reference (revision 0.1). Where it disagrees with this file, this file wins.

## Decisions (16 December 2026)

| Topic | Decision |
|---|---|
| Name | VGForma UI. Distribution `vgforma-ui`, import `vgforma_ui` (free on PyPI on 16 Dec 2026; trademark not checked) |
| Repo | Its own repository, separate from VGLense. No app code in it, and it never imports an app |
| Code | Written fresh. VGLense's `app/ui/vg_ui` is not copied: it follows QFluentWidgets' names, and this library must not recreate that one |
| Licence | MIT, copyright Paam Steps. **Private repository** until a decision to publish |
| Python | 3.14 first, because VGLense runs on it. 3.11–3.13 are claimed in `requires-python` but **not tested yet** |
| Qt | PySide6-Essentials only (6.12 tested). No Addons, WebEngine or GPL-only modules in core |
| Stylesheet ownership | The manager adds a marked block to the app style sheet and keeps everything else. Rules match only widgets with the `vgf` property. Components never set app-wide styles, palettes or QStyle |
| Dynamic properties | Never reuse built-in Qt property names (`size`, `font`...): `set_props` refuses them. Use `vgf_` names |
| Deferred | Utility-class compiler (`p-4 md:p-6`), CLI, MCP server, docs website, registry JSON. They return when outside developers use the library |
| Responsive visibility | When it arrives, it must never show a widget the app hid on purpose |

## M0: foundation (done, 16 Dec 2026)

- [x] Packaging (hatchling, src layout, `py.typed`), MIT licence, notices, AGENTS.md
- [x] Tokens, JSON theme schema v1 (`extends`, `@alias`), atomic validation with JSON paths
- [x] Presets Minimal and Enterprise, light and dark; WCAG contrast pairs tested
- [x] ThemeManager: install on an existing app, system mode, overrides, reduced motion, one signal per change
- [x] Button, TextInput, FormField, Text, Card, Separator, Row, Column, Page, Spacer, Gap
- [x] VirtualList over a lazily paged model and delegate; 100k rows; passes QAbstractItemModelTester
- [x] Gallery (`python -m vgforma_ui.gallery`)
- [x] 61 tests: theme, components, theme switch keeps widget state, 100 create/destroy cycles without leaked listeners
- [x] Wheel built and installed in a clean venv outside the source tree; gallery rendered from it
- [ ] **Open gate:** frozen build. A PyInstaller one-folder demo must load the packaged theme files
- [ ] **Open gate:** test on Python 3.11–3.13, or narrow `requires-python`
- [ ] **Open:** check by hand at 150% / 200% scaling and with a screen reader (Narrator)

## Implemented since M0 (unreleased)

- Icon, IconButton, themed_icon and 24 original vector symbols. Qt QAction sharing
  supports shortcuts, disabled state and checked state. See the Icons gallery page.
- NavigationView with stable page keys, labelled sections, pinned routes, footer widgets
  and a compact sidebar. The gallery uses the native window frame.
- Switch, Slider, ComboBox, SettingsExpander and AccentPicker, including reduced motion
  for animated controls and paired light/dark accents.
- Mist preset, inherited control styling, synchronized gallery selectors and Appearance preview.
- Optional Windows 11 Mica request for the native frame. Full client transparency remains open.
- Proxy-aware list selection and activation, initial theme notification and host QSS reapplication.

## M1 · Customization foundations (unreleased)

Read the [flexibility study](FLEXIBILITY_STUDY.md) for motivation and the
[customization guide](CUSTOMIZATION.md) for current public behavior. The study records a
pre-M1 review. Confirm remaining gaps against the implementation.

- [x] Opt-in schema 2 with inherited Button, TextInput and Card tokens, custom variants,
  extra colours and gradients, plus opt-in host precedence at equal QSS specificity.
- [x] Primary and soft tones, shapes, local ButtonAppearance and loading motion updates.
- [x] Manager-scoped app recipes and namespaced vector icons. Native input actions,
  SettingsRow and SettingsCard. The Customize gallery page exercises composition and density.
- [x] Compact, normal and comfortable density, font family and button weight, raised card
  surfaces, switch/expander easing and a pseudo-translated gallery smoke test.
- [ ] Extend component tokens and tones to additional controls as they gain use cases.
  Complete translation extraction, language change handling and native high-contrast testing.
- [ ] Evaluate per-window scopes, responsive layouts, richer typography and shadows after
  measuring the component pilot. Keep arbitrary code and selectors out of theme documents.

## Milestone A: what VGLense needs first

See [the component study](COMPONENT_STUDY.md) for dependencies and acceptance checks, and
[the flexibility study](FLEXIBILITY_STUDY.md) for the extension points (component tokens, recipe registry,
tones, slots) to build before adding many more components.

1. **Accessible help**: delayed Tooltip on hover and keyboard focus, with Escape dismissal
2. **Choice controls**: Checkbox and RadioGroup
3. **Inputs**: SearchInput (debounced), PasswordInput, TextArea, NumberInput
4. **Feedback**: ProgressBar, Spinner, Badge, Alert, Toast, EmptyState, **LoadingOverlay** (missing from the spec; VGLense's `busy.py`)
5. **Overlays**: Dialog, ConfirmDialog (including typed confirmation for risky actions), Tooltip, Menu, ContextMenu
6. **Navigation and shell**: Tabs, Toolbar, StatusBar, MainWindow, styled ScrollArea
7. **Settings**: SettingsSection using existing SettingsRow, SettingsCard and SettingsExpander
8. **Data**: async provider with cancellation (F-08), then **VirtualGrid** for thumbnails, Table

Each component is finished to the definition of done in AGENTS.md before the next one starts.

## Later

- Pilot in a second app (Vaultora), then fix the API where it breaks
- VGLense switches screen by screen, on a branch, comparing startup time and responsiveness
- Decide on going public. Only then: docs site, CLI, registry, MCP, a utility compiler if still wanted
- macOS and Linux runners
