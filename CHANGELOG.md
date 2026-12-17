# Changelog

## Unreleased

- Align stacked progress rails, improve rail contrast and use a higher-contrast loading icon tile.
- Add a configurable loading overlay show delay, optional named steps and coalesced announcements.

- Refine progress visuals with rounded rails, sizes, trailing values and optional motion.
- Give LoadingOverlay a lighter scrim, an optional task icon and a stable action row during cancellation.

- Add ProgressBar with native ranges and values, determinate and indeterminate modes,
  and a static busy indicator under reduced motion.
- Add LoadingOverlay with panel-local input blocking, progress and cancellation,
  focus restoration and a simulated import on the Progress gallery page.

- Add native tri-state Checkbox and exclusive RadioGroup with stable selection keys.
- Add owner-scoped Tooltip with delayed hover and keyboard focus, Escape dismissal and
  screen-aware placement. See the Choices gallery page.

- Add optional schema 2, inherited component tokens and custom button variants, extra colours
  and gradients, density, typography and easing. Keep schema 1 and default QSS ordering.
- Add scoped application recipes, icon sets, host_overrides, ButtonAppearance, tones,
  shapes, SettingsCard, SettingsRow and native input actions.
- Add the Customize gallery page and initial Qt translation support.

- Add 24 original scalable icons, Icon, themed_icon and accessible IconButton with QAction support.
- Add NavigationView with labelled sections, compact mode, persistent pages and pinned routes.
  The gallery now uses NavigationView and includes an interactive Icons page.

- Inherit control styling through theme documents, align ComboBox frames with TextInput
  and synchronize both gallery selectors with external theme changes and system appearance.

- Add SettingsExpander with keyboard focus restoration, reversible animation and reduced motion.
- Add AccentPicker and ThemeManager.set_accent with 16 paired light and dark colours.
  Try both on the gallery Appearance page.

- Add the Mist preset, Appearance gallery, themed ComboBox and selected option marker.
- Add optional Windows 11 frame Mica through set_window_mica, with a solid fallback.

- Add Slider with native keyboard and drag input, value tips and a completed-edit signal.
- Add Switch with native checkbox semantics, interruptible motion, RTL and a gallery page.
- Resolve VirtualList selection and activation through sorted and filtered proxy models.
- Publish the installed snapshot before notifying listeners. Add ThemeManager.reapply_stylesheet()
  for applications that replace their style sheet.

## 0.0.1 (unreleased, M0 foundation)

- Theme engine: token contract, JSON schema v1 with `extends` and `@alias`, Minimal and Enterprise presets (light
  and dark), overrides, system mode, reduced motion, WCAG contrast checks.
- Scoped style sheet that keeps the host application's own style sheet.
- Components: Button, TextInput, FormField, Text, Card, Separator.
- Layout: Row, Column, Page, Spacer, Gap.
- Data: VirtualList with a lazily paged model and painting delegate.
- Component gallery.
