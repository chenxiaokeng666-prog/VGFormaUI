---
name: vgforma-themes
description: Change VGForma UI theme tokens, presets, accent palettes, scoped Qt styles, host integration or Windows backdrop support.
---

# Theme and window integration

Read [AGENTS.md](../../../AGENTS.md). Work under `src/vgforma_ui/`.

- Trace `theme/tokens.py`, `theme/schema.py`, `resources/themes/`, `theme/manager.py` and
  `styles/qss.py` together. Preserve existing theme documents or document a migration.
  Resolve and validate before publishing. During first-install callbacks `current_theme()`
  must agree with the emitted snapshot. Invalid changes leave the last valid theme active.
- Select control styling through the inherited `ThemeSnapshot.control_style` field. A child
  theme keeps its own ID. For selectors, distinguish `mode_setting` from the resolved snapshot
  mode and block feedback signals when reflecting externally initiated changes.
- Check [the customization guide](../../../docs/CUSTOMIZATION.md) for schema 2. Keep v1
  strict. Resolve component references after semantic overrides. Keep snapshots immutable
  and verify rollback on invalid tokens or failing recipes. Validate new recipe declarations
  before generating QSS and retain the app-specific selector boundary.
- Declare component defaults and supported fields in `theme/controls.py` for new token groups.
  Read resolved values through `ThemeSnapshot.control()` in both painting and QSS. Test values
  across presets, densities, and explicit overrides. Keep schema 1 and inherited input defaults.
  Preserve raised Card surfaces when an overlay leaves its surface unset. Respect reduced motion
  for animation metrics and capture overlay show and minimum display timings when work begins.
  Capture a tooltip's delay when scheduled and keep its placement inside the available screen.
  Preserve route keys, selected page and compact state when navigation metrics change.
  Keep app-supplied icon actions and named accent swatch colors intact. Update virtual row
  geometry through the existing delegate and view layout so loaded data and selection survive.
  Keep the SettingsExpander outline above its header and body. The card reserves the border
  space, while the outline ignores pointer input and paints the visible edge.
  Keep scoped navigation and overlay label colors ahead of generic Text variant colors.
  Keep standalone divider thickness independent of expander dividers, and keep action icons
  independent of the standalone Icon size and color defaults.
- Preserve host QSS and the single marked library block. After a host replaces its sheet,
  `reapply_stylesheet()` restores scoped rules without changing the theme revision.
- Keep paired accent values in `theme/accents.py`. Test contrast across presets and modes,
  including hover, pressed and focus. Resetting an accent must restore host overrides.
- Qt 6.12 exhibited an access violation during repeated popup destruction and theme changes
  with combo frame QSS. Inspect `components/combo_box.py` before changing frame drawing.
  Run popup lifecycle tests and repeat theme switches in a separate test process.
  Read resolved ComboBox tokens in the painted frame. Mark and repolish owned scrollbar widgets
  directly so Qt refreshes cached selectors. Keep host scrollbars unmarked.
- Keep Windows calls behind platform and capability checks in `backdrop.py`. Preserve native
  frame behavior, system preferences and a readable opaque fallback. A successful DWM call
  confirms request acceptance only. Verify actual transparency on a visible native desktop
  before claiming it. Offscreen rendering exercises the fallback.
