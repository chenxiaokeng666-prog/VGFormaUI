# VGForma UI roadmap

`SPECIFICATION.md` is the long-term reference (revision 0.1). Where it disagrees with this file, this file wins.

## Decisions (16 December 2026)

| Topic | Decision |
|---|---|
| Name | VGForma UI. Distribution `vgforma-ui`, import `vgforma_ui` (free on PyPI on 16 Dec 2026; trademark not checked) |
| Repo | Its own repository, separate from Catalog app. No app code in it, and it never imports an app |
| Code | Written fresh. the catalog app's `app/ui/vg_ui` is not copied: it follows QFluentWidgets' names, and this library must not recreate that one |
| Licence | MIT, copyright Paam Steps. **Private repository** until a decision to publish |
| Python | 3.14 is the supported series. Packages declare `>=3.14,<3.15` |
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
- [ ] **Open:** check by hand at 150% / 200% scaling and with a screen reader (Narrator)

## Phase 0 release gates

- [x] Run the PyInstaller one-folder gallery outside the checkout. All three presets and 24 icons render in both modes.
- [x] Verify the declared Python 3.14 range and run the source and wheel suites on Python 3.14.
- [x] Document library state, commit and user-action signal semantics in AGENTS.md.
- [x] Capture the gallery with the Windows renderer and verify Segoe UI faces at 400, 600 and 700.

See the [Windows verification guide](VERIFICATION.md) to reproduce the checks.

## Phase 1 control polish

- Input tokens and alpha-aware painting for the ComboBox selection frame.
- Frameless radio group heading, themed scrollbars and rounded VirtualList interaction states.
- Correct tone hovers, button fallback ink, input size styling and tooltip focus behavior.
- Progress animation lifecycle outside painting and a minimum visible time for LoadingOverlay.

The [issue list](ISSUES.md) tracks the fixes. Manual Narrator and physical DPI verification remain open.

## Phase 2 component token pilot

- [x] Resolve component tokens for ComboBox, Checkbox, RadioGroup and Switch.
- [x] Resolve component tokens for Slider, ProgressBar and LoadingOverlay.
- [x] Resolve component tokens for Tooltip and NavigationView.
- [x] Resolve component tokens for IconButton, SettingsExpander, AccentPicker and VirtualList.
- [x] Resolve component tokens for Text, Separator and standalone Icon.
- [x] Demonstrate isolated overrides in the gallery with the example themes.
- [ ] Extend coverage to the remaining controls. Then complete tones, shared states,
  typography, elevation, icons, navigation and the shared popup surface.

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

## Plan from here (agreed 17 December 2026)

This plan replaces the earlier "Milestone A" list. Work the steps in order. Numbers in brackets are
IDs in the [issue list](ISSUES.md), which holds the detail and the current status of each item.
Background reading: [the component study](COMPONENT_STUDY.md) for dependencies and acceptance checks,
[the flexibility study](FLEXIBILITY_STUDY.md) for extension points, and the dated
[status review](STATUS_REVIEW.md) (commit `9bfa125`).

### Step 0: land the current work

- [x] Fix LoadingOverlay so `begin()` works straight after `finish()` (1.17), with a regression test.
- [x] Run pytest and ruff, then commit in three parts: Phase 0 gates, Phase 1 fixes, component token pilot.
- [x] Add the [API guidelines](API_GUIDELINES.md), the [component spec template](COMPONENT_SPEC_TEMPLATE.md)
  and the [design review checklist](DESIGN_REVIEW_CHECKLIST.md).

*Done when:* the working tree is clean and every agent starts from the same commit.

### Step 1: finish the foundation

- [x] Move Button, TextInput and Card onto resolved component tokens, so there is one token system (2.1).
- [x] Scrollbar tokens (2.12), explicit fixed defaults in `theme/controls.py` (2.13), ComboBox hover with a
  custom background (1.18), RadioGroup heading literals (1.19).
- [x] Icon cache (1.12, 6.1), then grow the icon set to about 80–120 with no reused meanings (6.2, 6.3).
- [x] Navigation without the space character (1.13) and an animated selection marker.
- [ ] Edge-to-edge rail and animated collapse (rest of 3.4).
- [x] Shared popup surface with screen clamping, based on Tooltip's positioning (2.11).
- [x] Monospace text role and popup elevation tokens.
- [ ] Rest of 2.5 (line height, tabular numbers), 2.6 and 3.2 (depth on cards and tooltips).

*Done when:* every existing control reads only component tokens and a theme can restyle each one; the
flexibility study's acceptance checks pass for all of them.

### Step 2: Catalog app shell

- [x] Menu / ContextMenu on `QMenu`, sharing the popup surface painting (4.21). Manual Narrator and scaling checks remain.
- [x] Themed ComboBox popup on the same surface (3.7). Manual checks are listed in ISSUES.
- [x] SegmentedControl / Tabs (4.24). Manual Narrator and scaling checks remain.
- [x] StatusBar (4.25). Manual Narrator and scaling checks remain.
- [x] LinkButton (4.30). Manual Narrator and scaling checks remain.
- [x] Badge and status dot (4.15). Manual Narrator and scaling checks remain.
- [x] TitleBar with snap layouts and a native fallback (4.26). Manual checks are listed in ISSUES.
- [x] Windows high-contrast detection and a high-contrast preset (7.3). Manual checks are listed in ISSUES.
- [x] SettingsSection (4.39) and the Settings screen rebuild: gallery page "Settings", checked with the Windows
  renderer in light and dark. Gaps it found are 4.33, 4.40 and 4.41 in ISSUES.
- [x] FlowLayout (4.36) wraps toolbars and groups to fit the available width. See the Flow layout gallery.
- [x] Narrow Settings rows and width-based sidebar collapse (4.58), demonstrated in the Settings gallery.
- [ ] General responsive container (2.10), for apps that need breakpoint-dependent layouts beyond these components.

*Done when:* the catalog app's **Settings** screen is rebuilt in the gallery from library parts only and matches
today's screenshot, checked with the Windows renderer in light and dark.

### Styling system (before the rest of Step 3)

Per-widget styling on top of themes, so one widget can look different without subclassing or QSS. Contract in
docs/specs/per-widget-styling.md. Done before more components are added, so they are built with it.

- [x] Stage 1: `style=` with nested `states` and `modes.dark`, fills, borders, radii and sizes, proved on Card and
  ProgressRing. Gallery page "Styling".
- [x] Stage 2: Button, and text colour on a styled Card (4.42).
- [x] Stage 3: named looks (`look=`) and styles for a whole area (`set_area_style`).
- [x] Stage 4: shadows, gradients as values, transitions, whole-widget opacity.
- [x] Stage 5: every other component, with a test that fails if a new component ships without `style=`.

### Step 3: feedback, dialogs and inputs

- [x] InfoBar and Toast (4.13, 4.14). Manual Narrator and scaling checks remain.
- [x] ProgressRing and EmptyState (4.12, 4.16). Manual Narrator and scaling checks remain.
- [x] ContentDialog and ConfirmDialog with typed confirmation for risky actions (4.19, 4.20). Manual checks are
  listed in ISSUES.
- [x] SearchBox (4.1). Manual Narrator, scaling and input-method checks remain.
- [x] DropZone (4.9). Manual Explorer drag, Narrator and scaling checks remain.
- [x] TextArea (4.3), PasswordInput (4.2). Manual Narrator, scaling and input-method checks remain.
- [x] Public ScrollArea (4.33). Manual Narrator and scaling checks remain.
- [x] Hero surface with a token-driven gradient (4.38). Manual Narrator and scaling checks remain.
- [x] the catalog app's Search screen rebuilt: gallery page "Search screen", on sample data, public API only (enforced by a
  test), checked with the Windows renderer in light, dark and high contrast. Gaps it found are 4.46 to 4.49.
- [ ] Every library string goes through Qt translation (8.1); Narrator pass on each new component (8.5).

*Done when:* the catalog app's **Search** screen is rebuilt from library parts, including the search pill, status
bar and hero surface.

### Sidebar patterns (spec: docs/specs/sidebar-patterns.md)

- [x] Trailing content and slots on NavigationView (4.50, 4.51).
- [x] Collapsible sections and nested routes (4.52).
- [x] Avatar and UserCard (4.53), NavigationRail (4.54).
- [x] Grove, Fintrack and Tessera gallery examples, public API only (enforced by a test), checked with the Windows
  renderer in light, dark and high contrast. Gaps they found are 4.55 to 4.57.
- [x] User card and account menu in a compact sidebar (4.56).
- [ ] Narrator pass and 150-200% scaling.
- Soft shadows are not part of this; they stay in styling Stage 4.

### Step 4: data and viewing

- [x] Async ListProvider with cancellation and stale-result handling (5.1). Spec: docs/specs/async-data.md.
- [x] VirtualList item templates (5.3), with a Detailed list gallery. Spec: docs/specs/virtual-list-templates.md.
- [x] VirtualGrid with a memory-bounded thumbnail cache (5.2). Spec: docs/specs/virtual-grid.md. The 100k benchmark is
  `tools/grid_benchmark.py`. Manual Narrator and scaling checks remain.
- [x] ImageViewer (5.5). Spec: docs/specs/image-viewer.md. Narrator is unchecked.
- [x] CompareViewer (5.6) links zoom and pan in the gallery and Catalog app catalog pilot. Spec: docs/specs/compare-viewer.md.

*Done when:* a 100k-item thumbnail grid scrolls smoothly, survives fast filter changes and cancels
cleanly, measured by a benchmark (9.5).

### Step 5: pilots and hardening

- [x] Search migration API prerequisites: GridItem tooltips (5.15) and dynamic SegmentedControl items (4.59).
- [ ] Catalog app switches screen by screen on a branch, comparing startup time and responsiveness (9.7).
- [ ] Manual 150% / 200% and mixed-DPI checks (9.3), screenshot regression tests on the Windows
  renderer (9.4), Windows CI (9.6).
- [ ] Second-app pilot (a secondary app), then fix the API where it breaks (9.8).

### Later: the complete library

The remaining P2 and P3 items in the issue list: more inputs (NumberBox, AutoSuggestBox, date and time
pickers, file pickers, TagInput, ColorPicker), TabView, CommandPalette, Flyout, Drawer, TeachingTip,
Grid, SplitPane, Expander, DataGrid, TreeView, FilterBar, charts, Windows integration (accent sync,
taskbar progress, window state, notifications, tray helper, translucent client area), live language
change, per-window themes and macOS and Linux runners. Decide on going public before any docs site,
CLI, registry, MCP server or utility compiler (10.6).

### Suggested split between agents

A proposal for the owner, not a rule. When agents work at the same time, each uses its own git worktree
and the owner merges one at a time. Only one agent changes `styles/qss.py` and `theme/controls.py` at a
time.

| Step | Agent A | Agent B | Agent C |
|---|---|---|---|
| 1 | Token migration for Button, TextInput and Card; 2.12, 2.13, 1.18, 1.19 | Icon cache and icon set; navigation polish | Popup surface spec, reviews before each commit |
| 2 | StatusBar, LinkButton, Badge | SegmentedControl / Tabs, TitleBar | Menu on the popup surface; checklist reviews |

### Rules for every step

- One component at a time. Write its spec from the [template](COMPONENT_SPEC_TEMPLATE.md) before coding,
  and run the [design review checklist](DESIGN_REVIEW_CHECKLIST.md) before marking it Done.
- Follow the [API guidelines](API_GUIDELINES.md) and the definition of done in AGENTS.md.
- Commit each finished step, have it reviewed, then update the issue list.
- Check visuals with the Windows renderer, in light and dark. No layout shift, nothing shown by colour alone,
  keyboard and screen reader checked.
