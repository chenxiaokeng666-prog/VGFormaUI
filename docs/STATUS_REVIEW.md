# VGForma UI status review

> **Dated snapshot (`9bfa125`, pre-M2):** Controls such as `Tooltip`, `Checkbox`, `RadioGroup`, `ProgressBar`, and `LoadingOverlay` marked missing below have since been built. See [ISSUES.md](ISSUES.md) and [ROADMAP.md](ROADMAP.md) for current status.

16 December 2026 · Review of commit `9bfa125` · Snapshot, not a release commitment

**M0 and the M1 customisation foundation are in place. No component from the proposed next phase exists yet.**
Before rebuilding Catalog app screens from library parts, add LoadingOverlay, StatusBar and a segmented tab strip to
the plan. Close the frozen-build gate early, because Catalog app ships as a PyInstaller build.

Read with [the roadmap](ROADMAP.md) (priorities), [the customisation guide](CUSTOMIZATION.md) (current public
behaviour), [the flexibility study](FLEXIBILITY_STUDY.md) (pre-M1 gaps) and [the component study](COMPONENT_STUDY.md).

## Evidence

- Working tree clean at `9bfa125`. 131 tests pass. `ruff check` passes. 39 public exports.
- Read the public exports, `theme/extensions.py`, `styles/registry.py`, the manager's registry APIs, Button,
  NavigationView, the customisation guide, the roadmap and the test names in `tests/widget/test_flexibility.py`.
- The seven acceptance checks in the flexibility study were matched to features and tests, not run separately.

## Done

### Components

| Group | Shipped |
|---|---|
| Basics | Button (variants, sizes, busy state, tones, shapes, local `ButtonAppearance`), Text, Separator |
| Inputs | TextInput (icon or action prefix and suffix), FormField, ComboBox, Switch, Slider |
| Settings | SettingsRow, SettingsCard, SettingsExpander, AccentPicker |
| Icons | 24 original vector icons, `Icon`, `IconButton`, `themed_icon`, namespaced app icon sets (`studio:mark`) |
| Navigation | NavigationView: stable route keys, sections, pinned footer, compact mode |
| Layout and data | Row, Column, Page, Spacer, Gap, Card (raised or gradient surface), VirtualList (proxy-aware) |
| Platform | `set_window_mica` for the native frame |

### Customisation foundation (roadmap M1)

| Flexibility-study item | Status |
|---|---|
| Component tokens | Done for Button, TextInput and Card (schema 2 `components`) |
| Recipe registry | Done: `register_recipe` / `unregister_recipe` for `app-<name>` widget kinds |
| Tones | Done: six tones, Button only (primary and soft) |
| Custom tokens | Done: `extra` colours and 2–8 stop gradients, validated |
| Override order | Done: opt-in `host_overrides=True` |
| Slots | Done: TextInput prefix and suffix, SettingsCard control slot |
| Density | Done: compact, normal, comfortable |
| Typography | Done: font family and button weight |
| Elevation | Done: raised card surface (no shadows) |
| Easing | Done: four curves for Switch and SettingsExpander |
| Icon registry | Done |
| Translation | Partial: 11 library strings use Qt translation; a pseudo-translated gallery test exists |

One acceptance check is narrower than written: recipes accept only 7 properties and only for `app-` kinds, so an
app cannot replace a built-in component's recipe.

## Pending

### Foundation gaps

- Component tokens and tones cover only Button, TextInput and Card. Switch, Slider, ComboBox, the settings
  controls and NavigationView still choose token names in their paint code.
- No shared state model for loading, error, read-only and selected.
- Typography has no type ramp, line height or text weights beyond buttons.
- Shadows beyond "raised", per-window themes and responsive layouts are not evaluated yet.
- Translation is incomplete: no string extraction, no handling of a language change at runtime.
- No high-contrast preset, and Windows high-contrast mode is not detected.
- No Grid, FlowLayout or SplitPane.

### Open since M0 (unticked in the roadmap)

- **Frozen build:** a PyInstaller one-folder demo must load the packaged theme files and icons.
- Python 3.11–3.13 untested (only 3.14 is installed). Test them or narrow `requires-python`.
- Hand checks at 150% and 200% scaling, with Narrator, and across mixed-DPI monitors.

### Components

None of the proposed next phase exists yet: Tooltip, Checkbox, RadioGroup, ContentDialog, InfoBar, Toast,
ProgressRing, SearchBox, NumberBox, DatePicker, CommandBar, MenuFlyout, TabView, an async provider with
cancellation, and VirtualGrid.

## Proposed next phase compared with the roadmap

The proposed order is:

1. Tooltip, Checkbox, RadioGroup
2. ContentDialog, InfoBar, Toast, ProgressRing
3. SearchBox, NumberBox, DatePicker
4. CommandBar, MenuFlyout, TabView
5. Async data provider and VirtualGrid

It matches the roadmap's first steps, but leaves out several parts the current Catalog app screens use:

| Catalog app needs | In the proposed phase | In the roadmap |
|---|---|---|
| LoadingOverlay (Catalog app `busy.py`) | No | Yes |
| StatusBar, small progress meter, status dot / Badge (Catalog app bottom bar) | No | Yes |
| Segmented tab strip (Settings: General, Search, Indexing…) | TabView only: document tabs that close and reorder, a different control | Tabs |
| EmptyState, Alert | No (InfoBar covers Alert) | Yes |
| PasswordInput, TextArea | No | Yes |
| TitleBar (the catalog app's custom title bar) | No | No |
| DatePicker | Yes | No |

The proposed phase suits a general Windows-app library. The roadmap follows today's Catalog app screens. To rebuild
the catalog app's Search and Settings screens from library parts, add LoadingOverlay, StatusBar and a segmented tab
strip. TitleBar is in neither plan.

## Documentation notes

- `FLEXIBILITY_STUDY.md` describes the state before M1. Its findings table still lists component tokens, recipes,
  density and icon registration as missing. The roadmap points readers to `CUSTOMIZATION.md` for current
  behaviour. Mark the table as historical, or update it.
- `CUSTOMIZATION.md` labels the customisation APIs experimental. Localisation, high contrast, per-window themes
  and multi-monitor DPI testing remain open.
