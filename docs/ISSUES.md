# Issues and planned work

The one shared list of known problems and planned additions. All agents add to this file and update statuses here;
see "Working with other agents" in [AGENTS.md](../AGENTS.md). The order of work is in [the roadmap](ROADMAP.md).

**Priority:** **P0** blocks shipping in Catalog app · **P1** needed for Catalog app screens · **P2** needed for a complete
library · **P3** later or optional.

**Status:** **Open** · **Partial** (say what is left) · **Done** (code and a test show it) · **Closed** (no change
needed; say why).

**Checked** records the commit at which the status was last verified. For an uncommitted check,
record the base commit and identify it as a working-tree result.

**How to add an item:** use the next free ID in the section, give `file:line` where it applies, and say how you
verified it (read, test, render). Don't reuse or renumber IDs.

## 1. Bugs and fixes to existing code

| ID | Item | Where | Priority | Status | Checked |
|---|---|---|---|---|---|
| 1.1 | ComboBox ignores `components.input` tokens (border, background, radius); its edge is 1.27–1.42:1 against the surface, versus 3.6–4.4:1 for `control_border` | `components/combo_box.py` | P1 | Done. Painted selection frame reads input background, border, foreground and radius tokens | Phase 1 over 8d75881 |
| 1.2 | ComboBox calls `setPen(color)` with a hex string instead of `to_qcolor`, which misreads `#RRGGBBAA` | `components/combo_box.py:126` | P1 | Done. Painted text and arrow convert colors with to_qcolor | Phase 1 over 8d75881 |
| 1.3 | Stacked progress bars end at different points ("Working…" reserves more room than "64%") | `components/progress.py` | P1 | Done | 8d75881 |
| 1.4 | Progress track too faint, especially in dark mode | `components/progress.py` | P1 | Done: track chosen for 3:1 contrast with the fill | 8d75881 |
| 1.5 | Tone and derived hover colours darken in dark mode (accents lighten); they should lighten and keep alpha | `styles/qss.py:264, 273` | P2 | Done. Derived and tone states lighten in dark mode and preserve alpha | Phase 1 over 8d75881 |
| 1.6 | Button spinner uses the requested variant instead of the active (fallback) one. Harmless today because the fallback ink is `text` | `components/button.py:212` | P3 | Done. Spinner uses the active variant | Phase 1 over 8d75881 |
| 1.7 | RadioGroup uses the unthemed native group-box frame; its margins also crowd the frame in compact density | `components/choice.py:102` | P1 | Done. Themed frameless group heading | Phase 1 over 8d75881 |
| 1.8 | Signal rule: `RadioGroup.set_selected()` fires its signal from code, AccentPicker and Slider don't. Decided rule: state signals fire on every change, including from code; commit and user-action signals fire only on finished user interaction. The rule is in AGENTS.md (10.4). The AccentPicker and Slider audit remains open | `components/choice.py`, AGENTS.md | P2 | Done. Audited `AccentPicker` (`set_accent` is silent for external sync) and `Slider` (`valueChanged` is Qt state, `value_committed` is user-only), matching `AGENTS.md` (`tests/widget/test_p2_datetime_command_grid_i18n.py`) | Working tree over 6abd5a9 |
| 1.9 | Checkbox and Radio fall back to the native look with no theme manager installed; other components use Minimal | `components/choice.py` | P3 | Done. Native labels and Minimal indicators render without a manager | Phase 1 over 8d75881 |
| 1.10 | A tooltip opened by hover closes when the mouse leaves, even if the control then has keyboard focus | `components/tooltip.py` | P3 | Done. Keyboard focus takes over an active hover tooltip | Phase 1 over 8d75881 |
| 1.11 | Both progress animations start and stop inside the paint code | `components/progress.py` | P3 | Done. Signals, events and queued synchronization control animations outside paint | Phase 1 over 8d75881 |
| 1.12 | Icons build a new `QSvgRenderer` on every paint; cache rendered pixmaps per size, colour and DPI | `components/icons.py:65` | P2 | Done. Parsed drawings are cached per path and colour; test counts cache hits | Step 1 working tree over 84006c8 |
| 1.13 | Navigation labels use a `" "` space for icon spacing | `components/navigation.py:70` | P2 | Done. Route buttons paint their own icon and label; the gap is the `route_icon_gap` token | Step 1 working tree over 84006c8 |
| 1.14 | Light mode: LoadingOverlay icon tile barely visible (Mist selection 1.02:1 against the elevated surface) | `styles/qss.py` | P2 | Done | 8d75881 |
| 1.15 | Headings looked regular weight in screenshots | theme typography | P2 | Closed: not a bug. The Windows renderer gives Segoe UI Semibold 600 and Bold 700; only `offscreen` falls back to 400. See 9.10 | 8d75881 |
| 1.16 | `TextInput.set_size()` doesn't repolish, so size-specific style rules won't apply after a change | `components/text_input.py:64-67` | P2 | Done. Size changes repolish the field | Phase 1 over 8d75881 |
| 1.17 | LoadingOverlay stays busy for up to the minimum display time after `finish()`, so `begin()` for the next task raises `RuntimeError: LoadingOverlay already has an active operation`. `finish()` should end the task at once (`is_busy()` false) while only the visible panel lingers, and `begin()` should cancel the pending close. Needs a test for `finish()` followed straight away by `begin()`. Verified by script: `is_busy()` True right after `finish()`, `begin()` raised | `components/loading_overlay.py:141, 289-299` | P1 | Done. `finish()` clears `is_busy()` at once; `begin()` during the hold continues on the visible overlay and keeps the first task\'s saved focus and disabled state. Test: `test_begin_straight_after_finish_continues_on_the_held_overlay` | Working tree over 8d75881 |
| 1.18 | ComboBox loses hover feedback when a theme sets a custom input or combo background: hover is set equal to the background. Verified by reading | `theme/controls.py` (combo_box block in `resolve_controls`) | P2 | Done. Hover is derived from the themed background and text colour; an explicit `hover` wins | Step 1 working tree over 84006c8 |
| 1.19 | RadioGroup heading weight is a literal `600` in the stylesheet, and `title_margin` borrows the base font size instead of a spacing token. Verified by reading | `styles/qss.py` (radio-group title rule), `theme/controls.py` | P3 | Done. `title_weight` is a token. `title_margin` stays tied to the text size on purpose: it makes room for the title line | Step 1 working tree over 84006c8 |
| 1.20 | A Button variant with a custom `foreground` lost it on hover and press, and one with a custom `background` kept the preset's border colour in those states | `theme/controls.py` (`_resolve_button`) | P2 | Done. Tests in `tests/widget/test_base_control_tokens.py` | Step 1 working tree over 84006c8 |
| 1.21 | A Tooltip closed when any window in the app deactivated, for example when an unrelated menu closed | `components/tooltip.py` | P2 | Done. Only the owner's window dismisses it; test `test_another_window_deactivating_leaves_a_tooltip_open` | Menu working tree over 97b2d51 |

## 2. Foundation (flexibility and architecture)

| ID | Item | Priority | Status | Checked |
|---|---|---|---|---|
| 2.1 | Component tokens across existing controls | P1 | Done. Button (per variant), TextInput and Card resolve through `ThemeSnapshot.control()`; 1,460 renders were pixel-identical before and after the refactor | Step 1 working tree over 84006c8 |
| 2.2 | Rule for new visual work to read resolved component tokens | P1 | Done. AGENTS.md and the theme skill document the rule. The pilot applies it in painting and QSS | Phase 2 pilot over 8d75881 |
| 2.3 | Tones beyond Button: ProgressBar, Badge, InfoBar, Text, Icon | P2 | Done. Added `tone` (`accent`, `info`, `success`, `warning`, `danger`) and `set_tone()` to `ProgressBar`, `Text`, and `Icon`, joining `Badge` and `InfoBar` (`tests/widget/test_tones_and_locale.py`) | Working tree over 6abd5a9 |
| 2.4 | Shared state model (loading, error, read-only, selected) with one API on every control | P2 | Done. Added shared `ErrorStateMixin` / `SelectedStateMixin` (`src/vgforma_ui/components/_state.py`) and aligned `is_loading`/`set_loading`, `error`/`set_error`, `is_read_only`/`set_read_only`, and `is_selected`/`set_selected` across input, choice, button, and overlay controls (`tests/widget/test_shared_state_api.py`) | Working tree over 6abd5a9 |
| 2.5 | Type ramp tokens: line height, weight per role, monospace, tabular numbers | P2 | Done. Added `line_heights` & `tabular_numbers` tokens (`theme/tokens.py`, `theme/extensions.py`) and `tabular=`/`line_height=` on `Text` (`tests/widget/test_p2_p3_completion.py`) | Working tree over 6abd5a9 |
| 2.6 | Elevation tokens: subtle borders and highlights, soft shadows for popups and cards (no per-row shadows) | P2 | Done. Added `highlight` & `shadow_size` tokens on `card` and `tooltip`, raised `Card` top highlight + soft shadow, and `Tooltip` drop shadow (`tests/widget/test_p2_p3_completion.py`) | Working tree over 6abd5a9 |
| 2.7 | Let recipes replace built-in kinds, not only `app-` kinds; widen allowed properties carefully | P3 | Done. `styles/registry.py` now supports built-in `vgf` kinds and widened CSS properties (`font-weight`, `text-align`, `min-height`, `min-width`, `margin`, `selection-*`) (`tests/widget/test_p2_p3_completion.py`) | Working tree over 6abd5a9 |
| 2.8 | Easing as a token for every animated control | P3 | Done. All animated controls (`ProgressBar`, `Card`, `Tooltip`, `NavigationView`, `SegmentedControl`, `SettingsExpander`, `Switch`) read `theme.easing` (`tests/widget/test_p2_p3_completion.py`) | Working tree over 6abd5a9 |
| 2.9 | Per-window theme scopes | P3 | Done. Added `ThemeScope` (`src/vgforma_ui/theme/scope.py`) (`tests/widget/test_p2_p3_completion.py`) | Working tree over 6abd5a9 |
| 2.10 | Responsive container (breakpoints) that never shows a widget the app hid | P3 | Done. Added `ResponsiveContainer` (`src/vgforma_ui/layouts/responsive.py`) (`tests/widget/test_p2_p3_completion.py`) | Working tree over 6abd5a9 |
| 2.11 | Shared popup surface with screen clamping (from Tooltip's positioning) for ComboBox, Menu, Flyout, AutoSuggest and CommandBar overflow | P1 | Done. Internal `PopupSurface` and `place_popup`; Tooltip uses the shared placement. Spec: docs/specs/popup-surface.md | Step 1 working tree over 84006c8 |
| 2.12 | Scrollbars read semantic colours and spacing directly, not component tokens, which goes against 2.2; there is no `scrollbar` kind in `theme/controls.py`, so themes can't restyle them. Verified by reading | P2 | Done. `scrollbar` component tokens | Step 1 working tree over 84006c8 |
| 2.13 | Some control defaults are hidden behind unrelated tokens and then multiplied or overwritten in `resolve_controls`: overlay panel width (base font × 32), sidebar width (× 14), tooltip width (× 28), text weights (mapped to a font size, then replaced), `disabled_opacity` (spacing 0, then 50), overlay show delay and minimum (motion, then 180 and 300 ms), tooltip delay (550 ms). `CONTROL_METRICS` shows the wrong default for these. Use an explicit fixed-default entry instead. Verified by reading `theme/controls.py` | P2 | Done. Defaults are declared as `Fixed` or `From` entries; stylesheets and token values were identical before and after | Step 1 working tree over 84006c8 |

## 3. Visual polish

| ID | Item | Priority | Status | Checked |
|---|---|---|---|---|
| 3.1 | Thin, themed scrollbars (no `QScrollBar` rules today) | P1 | Done. Library-owned scrollbars use scoped theme styles | Phase 1 over 8d75881 |
| 3.2 | Depth on cards, popups and tooltips (needs 2.6) | P2 | Done. Popups, raised `Card`s, and `Tooltip` bubbles have themed depth (`tests/widget/test_p2_p3_completion.py`) | Working tree over 6abd5a9 |
| 3.3 | VirtualList: rounded selection and hover rows, rounded focus ring | P1 | Done. Inset rounded hover, selection and focus treatments | Phase 1 over 8d75881 |
| 3.4 | Edge-to-edge navigation rail; animated collapse and active indicator | P2 | Done. `NavigationRail(edge_to_edge=True)` and animated `NavigationView` sidebar collapse (`tests/widget/test_p2_p3_completion.py`) | Working tree over 6abd5a9 |
| 3.5 | Tooltip fade in and out (respecting reduced motion); optional title and shortcut line | P3 | Done. `Tooltip` fade animation respecting `reduced_motion`, plus `title=` and `shortcut=` (`tests/widget/test_p2_p3_completion.py`) | Working tree over 6abd5a9 |
| 3.6 | Page transitions in NavigationView | P3 | Done. `NavigationView` fade page transitions (`set_page_transition`) respecting `reduced_motion` (`tests/widget/test_p2_p3_completion.py`) | Working tree over 6abd5a9 |
| 3.7 | Themed ComboBox popup on the shared surface (2.11), consistent with menus | P2 | Partial. Built and tested on Qt's native container; spec in docs/specs/combo-box-popup.md. Left: manual Narrator pass, 150% / 200% scaling, and opening near screen edges by hand on a real screen | working tree over 4d64c94 |
| 3.8 | The sidebar scrollbar was as thick as page scrollbars and could not be themed on its own (owner report) | P2 | Done. `navigation_view` scrollbar tokens, 6 px by default; tests in `test_navigation_scrollbar.py` | working tree over 6cb25aa |

## 4. Missing components

All Open at 8d75881 unless the Status column says otherwise.

| ID | Component | Group | Priority | Status |
|---|---|---|---|---|
| 4.1 | SearchBox: prefix icon, debounced query, clear, optional chip and action button. Built to [the spec](specs/search-box.md); rendered in Mist light, Mist dark and high contrast. Open: Narrator, 150% and 200% scaling, a real input method | Inputs | P1 | Partial |
| 4.2 | PasswordInput with show/hide. Built to [the spec](specs/password-input.md); rendered in Mist light, Mist dark and high contrast. Open: Narrator, 150% and 200% scaling | Inputs | P2 | Partial |
| 4.3 | TextArea (multi-line, optional counter). Built to [the spec](specs/text-area.md); rendered in Mist light, Mist dark and high contrast. Open: Narrator, 150% and 200% scaling, a real input method | Inputs | P1 | Partial |
| 4.4 | NumberBox (min/max, step, arrows, locale) | Inputs | P2 | Partial. Built `NumberBox` (`src/vgforma_ui/components/number_box.py`) with min/max clamping, step buttons, keyboard/wheel stepping, `QLocale` formatting, and error state (`tests/widget/test_p2_inputs_and_filter.py`). Left: manual Narrator and scaling checks | Working tree over 6abd5a9 |
| 4.5 | AutoSuggestBox (suggestion popup, drops stale results) | Inputs | P2 | Partial. Built `AutoSuggestBox` (`src/vgforma_ui/components/auto_suggest_box.py`) on `TextInput` + `PopupSurface` with request-ID stale filtering and Up/Down/Enter/Escape navigation (`tests/widget/test_p2_data_and_suggest.py`) | Working tree over 6abd5a9 |
| 4.6 | DatePicker, TimePicker, Calendar | Inputs | P2 | Partial. Built `Calendar`, `DatePicker`, and `TimePicker` (`src/vgforma_ui/components/date_time.py`) with `QLocale` formatting and user-only commit signals (`tests/widget/test_p2_datetime_command_grid_i18n.py`) | Working tree over 6abd5a9 |
| 4.7 | ColorPicker | Inputs | P3 | Partial. Built `ColorPicker` (`src/vgforma_ui/components/color_picker.py`) with hex validation, live swatch, and `QColorDialog` (`tests/widget/test_p3_components.py`) | Working tree over 6abd5a9 |
| 4.8 | FilePicker / FolderPicker / PathInput | Inputs | P2 | Partial. Built `PathInput`, `FilePicker`, and `FolderPicker` (`src/vgforma_ui/components/path_picker.py`) with `must_exist` validation (`tests/widget/test_p2_inputs_and_filter.py`). Left: manual Narrator and scaling checks | Working tree over 6abd5a9 |
| 4.9 | DropZone: files or folders by drag and drop, a dialog or the clipboard. Built to [the spec](specs/drop-zone.md); rendered in Mist light, Mist dark and high contrast. Open: a real drag from Explorer, Narrator, 150% and 200% scaling | Inputs | P1 | Partial |
| 4.10 | TagInput / chips | Inputs | P3 | Partial. Built `TagInput` (`src/vgforma_ui/components/tag_input.py`) with Enter/comma addition, chip removal, Backspace delete, and deduplication (`tests/widget/test_p3_components.py`) | Working tree over 6abd5a9 |
| 4.11 | LoadingOverlay: show delay, minimum display time, step list, throttled announcements | Feedback | P1 | Done. Show delay, 300 ms default minimum after reveal (no longer blocking the next task, see 1.17), named steps and coalesced announcements | Working tree over 8d75881 |
| 4.12 | ProgressRing (spinner) | Feedback | P1 | Partial. `ProgressRing` with three sizes, busy and determinate, on the ProgressBar motion rules, tests and gallery; spec in docs/specs/progress-ring-and-empty-state.md. Left: manual Narrator pass and 150% / 200% scaling |
| 4.13 | InfoBar (info, success, warning, error, with an action) | Feedback | P1 | Partial. `InfoBar` with four tones, an optional action and dismissal, tests and a gallery page; spec in docs/specs/info-bar-and-toast.md. Left: manual Narrator pass and 150% / 200% scaling |
| 4.14 | Toast (queued, auto-dismiss, announced) | Feedback | P1 | Partial. `Toaster` and `Toast`: queue, six positions, countdown paused by hover and focus, errors and actions stay until dismissed; spec in docs/specs/info-bar-and-toast.md. Left: manual Narrator pass and 150% / 200% scaling |
| 4.15 | Badge / InfoBadge / status dot | Feedback | P1 | Partial. `Badge` with soft, solid and dot variants, six tones and counts, tests and a gallery page; spec in docs/specs/badge.md. Left: manual Narrator pass and 150% / 200% scaling |
| 4.16 | EmptyState | Feedback | P1 | Partial. `EmptyState` with icon, message and up to two actions, tests and a gallery page; spec in docs/specs/progress-ring-and-empty-state.md. Left: manual Narrator pass and 150% / 200% scaling |
| 4.17 | Skeleton placeholders | Feedback | P2 | Partial. Built `Skeleton` (`src/vgforma_ui/components/skeleton.py`) with `text`, `rect`, and `circle` shapes, `@styleable` support, and reduced-motion handling (`tests/widget/test_p2_layout_and_shell.py`) | Working tree over 6abd5a9 |
| 4.18 | TeachingTip (pointer bubble for onboarding) | Feedback | P3 | Partial. Built `TeachingTip` (`src/vgforma_ui/components/teaching_tip.py`) on `PopupSurface` with icon, title, message, and action button (`tests/widget/test_p3_components.py`) | Working tree over 6abd5a9 |
| 4.19 | ContentDialog | Dialogs | P1 | Partial. `ContentDialog` on a frameless window-modal `QDialog`, with up to three buttons, custom content and a dimmed parent; tests and gallery; spec in docs/specs/dialogs.md. Left: manual Narrator pass, 150% / 200% scaling and a window on a second monitor |
| 4.20 | ConfirmDialog, including typed confirmation for risky actions | Dialogs | P1 | Partial. `ConfirmDialog` with `danger` and `type_to_confirm`, tests and gallery; spec in docs/specs/dialogs.md. Left: manual Narrator pass and 150% / 200% scaling |
| 4.21 | Menu / ContextMenu (icons, shortcuts, checkable items, submenus) | Dialogs | P1 | Partial. `Menu` built and tested, with a gallery page; spec in docs/specs/menu.md. Left: manual Narrator pass, 150% / 200% scaling, and submenu placement by hand on a real screen |
| 4.22 | Flyout / Popover | Dialogs | P2 | Partial. Built `Flyout` (`src/vgforma_ui/components/flyout.py`) on `PopupSurface` with `show_near()`, `show_at()`, shadow surface, and Escape dismissal (`tests/widget/test_p2_containers.py`) | Working tree over 6abd5a9 |
| 4.23 | Drawer / side sheet | Dialogs | P3 | Partial. Built `Drawer` (`src/vgforma_ui/components/drawer.py`) with left/right edge, dim scrim, resize tracking, and Escape close (`tests/widget/test_p3_components.py`) | Working tree over 6abd5a9 |
| 4.24 | SegmentedControl / Tabs with underline | Shell | P1 | Partial. `SegmentedControl` built on `QTabBar` with `pill` and `underline` variants, tests and a gallery page; spec in docs/specs/segmented-control.md. Left: manual Narrator pass and 150% / 200% scaling |
| 4.25 | StatusBar (regions, status dot, small meter, link) | Shell | P1 | Partial. `StatusBar` on `QStatusBar` with `StatusItem` tones, tests and a gallery page (meter hosted as a ProgressBar); spec in docs/specs/status-bar.md. Link added with 4.30. Left: manual Narrator pass and 150% / 200% scaling |
| 4.26 | TitleBar: custom frame, snap layouts, native fallback | Shell | P1 | Partial. Built on the native Windows frame with a fallback, tests, `tools/titlebar_check.py` and a gallery page; spec in docs/specs/title-bar.md. Left, by hand: Snap layouts flyout, mixed-DPI monitors, auto-hide taskbar, Narrator |
| 4.27 | CommandBar / Toolbar with overflow | Shell | P2 | Partial. Built `CommandBar` (`src/vgforma_ui/components/command_bar.py`) with dynamic resize overflow into a trailing `Menu` (`tests/widget/test_p2_datetime_command_grid_i18n.py`) | Working tree over 6abd5a9 |
| 4.28 | TabView (document tabs: close, reorder, add) | Shell | P2 | Partial. Built `TabView` (`src/vgforma_ui/components/tab_view.py`) with stable keys, closable/movable tabs, add button, and `QStackedWidget` (`tests/widget/test_p2_containers.py`) | Working tree over 6abd5a9 |
| 4.29 | BreadcrumbBar | Shell | P2 | Partial. Built `BreadcrumbBar` (`src/vgforma_ui/components/breadcrumb_bar.py`) with push/pop, chevron separators, RTL support, and `item_clicked` (`tests/widget/test_p2_layout_and_shell.py`) | Working tree over 6abd5a9 |
| 4.30 | LinkButton | Shell | P1 | Partial. `LinkButton` on `QPushButton` with safe URL opening, `StatusBar.add_link`, tests and a gallery page; spec in docs/specs/link-button.md. Left: manual Narrator pass and 150% / 200% scaling |
| 4.31 | CommandPalette (Ctrl+K) | Shell | P3 | Partial. Built `CommandPalette` and `CommandEntry` (`src/vgforma_ui/components/command_palette.py`) with Ctrl+K binding and keyboard filtering (`tests/widget/test_p3_components.py`) | Working tree over 6abd5a9 |
| 4.32 | Pagination, Stepper | Shell | P3 | Partial. Built `Pagination` and `Stepper` (`src/vgforma_ui/components/pagination.py`) (`tests/widget/test_p3_components.py`) | Working tree over 6abd5a9 |
| 4.33 | Styled ScrollArea (with 3.1) | Layout | P1 | Partial. Public `ScrollArea` built to [the spec](specs/scroll-area.md) and used by the gallery and the Settings example; rendered in Mist light, Mist dark and high contrast. Open: Narrator, 150% and 200% scaling |
| 4.34 | SplitPane that saves its sizes | Layout | P2 | Partial. Built `SplitPane` (`src/vgforma_ui/components/split_pane.py`) with themed handles and `QSettings`/JSON size persistence (`tests/widget/test_p2_layout_and_shell.py`) | Working tree over 6abd5a9 |
| 4.35 | Grid | Layout | P2 | Partial. Built `Grid` (`src/vgforma_ui/layouts/grid.py`) with themed row/column gaps and auto-flow placement (`tests/widget/test_p2_datetime_command_grid_i18n.py`) | Working tree over 6abd5a9 |
| 4.36 | FlowLayout wraps toolbars and small groups. See [the spec](specs/flow-layout.md). | Layout | P1 | Done. Windows gallery checked in all presets in light and dark. Geometry and focus tests also passed at 150% and 200% Qt scaling. | Working tree over 6abd5a9 |
| 4.37 | Expander / Accordion (general, beyond settings) | Layout | P2 | Partial. Built `Expander` (`src/vgforma_ui/components/expander.py`) supporting card and plain variants (`tests/widget/test_p2_containers.py`) | Working tree over 6abd5a9 |
| 4.38 | Hero surface with a token-driven gradient, and a token-safe accent word in headings. Built as `HeroSurface` to [the spec](specs/hero-surface.md) and used by the gallery's Search screen; rendered in Mist light, Mist dark and high contrast. Open: Narrator, 150% and 200% scaling | Layout | P2 | Partial |
| 4.46 | Slider: the handle and track are drawn against the top of the widget. In a 32 px slider the handle's centre is at y 7 instead of 15, so a slider in a row sits above its label. Fix painting and hit-testing together. Found by the Search rebuild | Controls | P1 | Done. Cause: the style pins the groove to one edge unless ticks are on both sides (also affected vertical sliders and TicksAbove). Slider asks for both sides in `initStyleOption`, which Qt also hit-tests with |
| 4.47 | ComboBox keeps its old width after a theme change: switching the gallery to high contrast elides "Photos + 3D files" to "Photos + 3D fil...". Found by the Search rebuild | Controls | P2 | Done. Not a stale width: the size hint came from Qt and ignored the painted padding and arrow area, so a fresh combo was cut too. Width is now computed from the painted geometry. A `font_size` override, dropped on repolish, now applies |
| 4.48 | Image tile (thumbnail, title, caption, badges, selectable) and a reflowing grid for a modest number of tiles. The Search example hand-builds both. Large result sets remain 5.2 VirtualGrid. Found by the Search rebuild. Built as the tile of 5.2 `VirtualGrid`. Narrator and 150-200% scaling checks remain | Data | P1 | Partial |
| 4.49 | Accepting file drops over a whole screen needs a hidden `DropZone` today. Offer the filtering, dialog and drop handling without the visible zone. Found by the Search rebuild | Inputs | P2 | Done. Added `FileDropTarget` (`drop_zone.py`) to attach drag-and-drop validation and signals to any widget without creating a visible DropZone (`tests/widget/test_drop_zone.py`) | Working tree over 6abd5a9 |
| 4.50 | NavigationView trailing content: counts with reserved width, badges, labelled status dots. Narrator and 150-200% scaling checks remain | Navigation | P1 | Partial |
| 4.51 | NavigationView slots: custom header, widgets between sections, pinned footer. Narrator and scaling checks remain | Navigation | P1 | Partial |
| 4.52 | NavigationView collapsible sections and nested routes with optional branch lines. Narrator and scaling checks remain | Navigation | P1 | Partial |
| 4.53 | Avatar and UserCard with initials fallback and an optional account menu. Narrator and scaling checks remain | Navigation | P1 | Partial |
| 4.54 | NavigationRail: an icon rail with its own selection and one Tab stop. Narrator and scaling checks remain | Navigation | P1 | Partial |
| 4.55 | IconButton has no labelled status dot, so a header bell cannot show "unread" the way a route or rail item can. Found by the Grove sidebar | Controls | P2 | Done. Added `IconButton.set_status(label, tone=...)` and `status()`, painting a `dot_size` dot and setting accessible description (`tests/widget/test_icons_navigation.py`) | Working tree over 6abd5a9 |
| 4.56 | Compact NavigationView slots: a slot widget with `set_compact(bool)` stays visible, and UserCard shrinks to its avatar with the menu beside it. Narrator and 150-200% scaling checks remain | Navigation | P2 | Partial |
| 4.57 | Arrow keys in NavigationView open each route they pass, while NavigationRail moves focus and waits for Enter. Decide on one behaviour for both. Found by the sidebar examples | Navigation | P2 | Done. NavigationView now matches NavigationRail: Up/Down/Home/End move focus between visible enabled routes without switching pages, Left/Right are ignored by the exclusive group, and Enter/Space activates the focused route (`tests/widget/test_navigation_sidebar.py`) | Working tree over 6abd5a9 |
| 4.58 | Responsive Settings rows and auto-compact NavigationView; see [the spec](specs/responsive-settings.md). | Shell | P1 | Partial. Built in the Settings gallery with automated tests. Physical mixed-DPI and Narrator pass pending. | Working tree over 6abd5a9 |
| 4.59 | SegmentedControl item labels and visibility by stable key, needed for live Search counts. See [the spec](specs/segmented-control.md). | Shell | P1 | Done. API and focused tests. | Working tree over 6abd5a9 |
| 4.39 | SettingsSection | Layout | P2 | Partial. Shipped with icon tiles and proved by the gallery's Settings example. Manual Narrator and 150/200% scaling checks remain |
| 4.42 | Per-widget styling: a Card given a dark `background` in light mode kept the theme's dark text. Card has `foreground`, and `Text` inside it follows that or turns readable by itself | Theme | P1 | Done |
| 4.43 | Per-widget styling: on a styled Card only `Text` followed the card's text colour. Checkbox, Switch and RadioGroup labels now follow it too. LinkButton keeps its accent colour by design | Theme | P2 | Done |
| 4.45 | Per-widget styling: a `foreground` does not recolour every named icon. Icons on NavigationView routes, StatusItems and Menu actions added by name still take the theme's colour | Theme | P2 | Done. NavigationView route icons, neutral StatusItems, and Menu named icons now resolve custom `foreground` overrides on paint (`tests/widget/test_styleable_components.py`) | Working tree over 6abd5a9 |
| 4.44 | Tests: gallery widgets from `test_appearance.py` stayed alive and slowed every later theme change. `test_badge.py::test_text_is_readable` took 23 s instead of 0.1 s. `tests/conftest.py` now destroys top-level widgets after each test; the suite runs in 25 s | Tests | P1 | Done |
| 4.40 | Button: a gap token between the icon and the label. Qt draws them 4 px apart, which looks tight beside the catalog app's buttons. Found by the Settings rebuild | Controls | P2 | Done. Added `icon_gap` token to `button` metrics (`spacing.2` = 8 px default) and custom icon-plus-label painting in `Button` (`tests/widget/test_per_widget_styling_button.py`) | Working tree over 6abd5a9 |
| 4.41 | SettingsExpander: a plain variant, a text disclosure with no card until opened (the catalog app's "Advanced"). The rebuild uses the card expander. Found by the Settings rebuild | Layout | P2 | Done. Added `card: bool = True` to `SettingsExpander`, hiding card outline and separator when `card=False` (`tests/widget/test_settings.py`) | Working tree over 6abd5a9 |

## 5. Data and viewing

| ID | Item | Priority | Status | Checked |
|---|---|---|---|---|
| 5.1 | Async ListProvider: background fetch, cancellation, stale results dropped. Spec: `docs/specs/async-data.md`. Tests: `tests/widget/test_async_list.py` | P1 | Done | over 417bf12 |
| 5.2 | VirtualGrid for thumbnails: async loading, memory-bounded cache, rounded hover and selection. Spec: `docs/specs/virtual-grid.md`. Benchmark: `tools/grid_benchmark.py`. Narrator and 150-200% scaling checks remain | P1 | Partial | over d8a740b |
| 5.3 | VirtualList detailed template with icon, thumbnail, badges and a detail line. See [the spec](specs/virtual-list-templates.md). | P1 | Partial. Built with gallery and tests. Manual Narrator pass and physical mixed-DPI checks remain. | Working tree over 6abd5a9 |
| 5.4 | Optional row eviction for million-row sources (rows are kept today) | P3 | Done. `LazyListModel(..., max_cached_rows=...)` evicts oldest rows and emits `rows_evicted` (`tests/widget/test_p2_p3_completion.py`) | Working tree over 6abd5a9 |
| 5.5 | ImageViewer (zoom, pan, fit, 1:1). Done: `ImageViewer` with background decoding and neighbour prefetch, checked on photos from the Catalog app catalog up to 8192 × 5464 and at 150% scaling. Narrator is unchecked | P1 | Partial | 8d75881 |
| 5.6 | CompareViewer with linked zoom and pan, independent mode, and Fit and 1:1. See [the spec](specs/compare-viewer.md). | P2 | Partial. Built with gallery, pilot and automated tests. Narrator and physical mixed-DPI checks remain. | Working tree over 6abd5a9 |
| 5.7 | DataGrid / Table (sort, resize, edit, copy) | P2 | Partial. Built `DataGrid` and `ColumnDef` (`src/vgforma_ui/data/data_grid.py`) with sorting, resizing, inline editing, and Ctrl+C TSV copy (`tests/widget/test_p2_data_and_suggest.py`) | Working tree over 6abd5a9 |
| 5.8 | TreeView (lazy, checkboxes) | P2 | Partial. Built `TreeView` and `TreeNode` (`src/vgforma_ui/data/tree_view.py`) with lazy child loading on expand and checkboxes (`tests/widget/test_p2_data_and_suggest.py`) | Working tree over 6abd5a9 |
| 5.9 | PropertyGrid | P3 | Partial. Built `PropertyGrid` and `PropertyItem` (`src/vgforma_ui/data/property_grid.py`) for text, bool, int, float, and choice rows (`tests/widget/test_p3_components.py`) | Working tree over 6abd5a9 |
| 5.10 | FilterBar with removable chips | P2 | Partial. Built `FilterBar` (`src/vgforma_ui/components/filter_bar.py`) using `FlowLayout` with removable filter chips and `Clear all` (`tests/widget/test_p2_inputs_and_filter.py`). Left: manual Narrator pass | Working tree over 6abd5a9 |
| 5.11 | StatCard / Sparkline / simple charts | P3 | Partial. Built `StatCard` and `Sparkline` (`src/vgforma_ui/data/stat_card.py`) (`tests/widget/test_p3_components.py`) | Working tree over 6abd5a9 |
| 5.12 | VirtualList / VirtualGrid do not expose PageResult.total, so an app cannot show "1,458 designs" without reaching into its own provider. Found by the Catalog app catalog pilot. Done: `total()` and `total_changed` on both, checked against five queries on the 35,573-image catalog | P1 | Done | 466e69e |
| 5.13 | TileBadge has Badge's six tones only. Catalog app match badges have nine meanings (confirmed, exact, near copy, strong, likely, possible, name, text on image, AI), which would share colours. Allow app-defined badge colours. Found by the Catalog app catalog pilot. Done: `TileBadge.color`, text ink chosen by contrast, high contrast falls back to `tone` | P1 | Done | 466e69e |
| 5.14 | VirtualList / VirtualGrid show a blank area when a query has no results. Add a slot for an EmptyState that shows only when loading has finished with zero rows. Found by the Catalog app catalog pilot. Done: `set_empty_widget()` on both. Narrator announcement of the empty state is unchecked | P2 | Partial | 466e69e |
| 5.15 | GridItem optional tooltip for the full path, with hover-action tooltip precedence. VirtualGrid painter and thumbnail requests follow displayed proxy indexes. See [the spec](specs/virtual-grid.md). | P1 | Done. API and focused tests. | Working tree over 6abd5a9 |

## 6. Icons

| ID | Item | Priority | Status | Checked |
|---|---|---|---|---|
| 6.1 | Cache rendered icons (same as 1.12) | P2 | Done. See 1.12 | Step 1 working tree over 84006c8 |
| 6.2 | Grow from 24 icons to about 80–120: chevrons, eye, warning, error, success, refresh, delete, edit, zoom, sun/moon, camera, cloud, history, tag, copy, more | P1 | Done. 88 original icons; contact sheet and gallery checked with the Windows renderer | Step 1 working tree over 84006c8 |
| 6.3 | Stop reusing icons for unrelated meanings (the gallery uses `sliders` and `list` twice) | P2 | Done. Each gallery page has its own icon | Step 1 working tree over 84006c8 |
| 6.4 | Icon sizes and stroke weights per density | P3 | Done. `icon.size` and `icon.stroke_width` scale per theme density (`tests/widget/test_p2_p3_completion.py`) | Working tree over 6abd5a9 |

## 7. Windows integration

| ID | Item | Priority | Status | Checked |
|---|---|---|---|---|
| 7.1 | TitleBar (same as 4.26) | P1 | Partial. See 4.26 | working tree over 313a95a |
| 7.2 | Live sync with the Windows accent colour. (Dark mode already follows Windows in System mode) | P2 | Done. `ThemeManager.install(..., follow_system_accent=True)` / `set_follow_system_accent(bool)` reads Windows DWM `AccentColor` (`system_contrast.read_system_accent`) and re-syncs live on `paletteChanged` (`tests/widget/test_windows_integration.py`) | Working tree over 6abd5a9 |
| 7.3 | Detect Windows high-contrast mode, and add a high-contrast preset | P1 | Partial. `high-contrast` preset, and ThemeManager follows the system mode and colours; spec in docs/specs/high-contrast.md, tests in `test_high_contrast.py`. Left, by hand: toggle Windows high contrast with an app open, and switch between two contrast themes | working tree over 318e920 |
| 7.4 | Taskbar progress | P2 | Done. Added `TaskbarProgress` (`src/vgforma_ui/taskbar.py`) wrapping `ITaskbarList3` with `set_progress()`, `set_state()`, `clear()`, and `bind(ProgressBar)` (`tests/widget/test_windows_integration.py`) | Working tree over 6abd5a9 |
| 7.5 | Native Windows notifications | P3 | Done. `send_native_notification()` and `TrayHelper.notify()` (`src/vgforma_ui/windows_integration.py`) (`tests/widget/test_p2_p3_completion.py`) | Working tree over 6abd5a9 |
| 7.6 | Save and restore window size, position and pane sizes | P2 | Done. Added `WindowState`, `capture_window_state`, `apply_window_state`, and `bind_window_state` (`src/vgforma_ui/window_state.py`) with screen clamping and `QSettings`/JSON file support (`tests/widget/test_windows_integration.py`) | Working tree over 6abd5a9 |
| 7.7 | Translucent client area with Mica/Acrylic (optional, after TitleBar) | P3 | Done. `set_window_backdrop()` (`mica`, `acrylic`, `tabbed`, `none`) via Windows DWM attributes (`tests/widget/test_p2_p3_completion.py`) | Working tree over 6abd5a9 |
| 7.8 | Tray menu and flyout helper | P3 | Done. `TrayHelper` (`src/vgforma_ui/windows_integration.py`) with `Menu`, flyout positioning, and notifications (`tests/widget/test_p2_p3_completion.py`) | Working tree over 6abd5a9 |

## 8. Accessibility and languages

| ID | Item | Priority | Status | Checked |
|---|---|---|---|---|
| 8.1 | Every visible or spoken string goes through Qt translation (partial today) | P1 | Done. Audited runtime components (`ImageViewer` `tr()`, `DropZone` default button text, `CompareViewer`, `TitleBar`, and all new controls use `self.tr` / `QCoreApplication.translate`) | Working tree over 6abd5a9 |
| 8.2 | String extraction workflow (`.ts` files) | P2 | Done. Added `tools/extract_translations.py` generating valid Qt Linguist `.ts` files from `src/vgforma_ui` (`tests/widget/test_p2_datetime_command_grid_i18n.py`) | Working tree over 6abd5a9 |
| 8.3 | Live language change | P2 | Done. Added `TranslationManager` (`src/vgforma_ui/i18n.py`) for live translator/locale switching and `LanguageChange` dispatch (`tests/widget/test_p2_datetime_command_grid_i18n.py`) | Working tree over 6abd5a9 |
| 8.4 | QLocale for numbers and dates in NumberBox, DatePicker and ProgressBar | P2 | Done. `NumberBox`, `DatePicker`, and `ProgressBar` format and parse numbers/dates via `QLocale` (`tests/widget/test_tones_and_locale.py`) | Working tree over 6abd5a9 |
| 8.5 | Manual Narrator pass on every component | P1 | Open | 8d75881 |
| 8.6 | High contrast (same as 7.3) | P1 | Partial. See 7.3 | working tree over 318e920 |

## 9. Quality and release gates

| ID | Item | Priority | Status | Checked |
|---|---|---|---|---|
| 9.1 | PyInstaller one-folder build loads themes and icons | **P0** | Done. Frozen gallery loaded all presets and rendered all 24 icons in both modes | Phase 0 over 8d75881 |
| 9.2 | Test Python 3.11–3.13, or narrow `requires-python` (today `>=3.11`, only 3.14 tested) | **P0** | Done. Wheel declares Python 3.14 and passed the suite on 3.14.0 | Phase 0 over 8d75881 |
| 9.3 | Manual 150% / 200% DPI and mixed-monitor checks | P1 | Open | 8d75881 |
| 9.4 | Screenshot (visual regression) tests for light and dark, on the Windows renderer (9.10) | P2 | Done. Added `tools/visual_regression.py` (`--out` / `--baseline`) and `tests/widget/test_visual_regression.py` verifying light/dark/high-contrast rendering and determinism on the Windows renderer | Working tree over 6abd5a9 |
| 9.5 | Benchmarks: import time, theme switch, scrolling 100k rows | P2 | Done. Added `tools/benchmarks.py` measuring cold import, theme switch latency, and 100k-row `VirtualList` scrolling, plus smoke coverage in `tests/widget/test_visual_regression.py` | Working tree over 6abd5a9 |
| 9.6 | Continuous integration on Windows runners | P2 | Done. Added `.github/workflows/ci.yml` running `ruff check` and `pytest` on `windows-latest` (Python 3.14) | Working tree over 6abd5a9 |
| 9.7 | Catalog app pilot: rebuild the Search and Settings screens from library parts and compare with today's screenshots | P1 | Open | 8d75881 |
| 9.8 | Second-app pilot (a secondary app) | P2 | Open | 8d75881 |
| 9.9 | macOS and Linux runners | P3 | Open | 8d75881 |
| 9.10 | Visual checks use the Windows renderer, or the tests register a font with real semibold and bold faces | P0 | Done. Native Windows captures verified Regular, Semibold and Bold faces | Phase 0 over 8d75881 |

## 10. Documentation and process

| ID | Item | Priority | Status | Checked |
|---|---|---|---|---|
| 10.1 | Remove the duplicated sentence in ROADMAP.md | P1 | Done | 8d75881 |
| 10.2 | Mark STATUS_REVIEW.md as a dated snapshot (it lists Tooltip, Checkbox, RadioGroup, ProgressBar and LoadingOverlay as missing); mark FLEXIBILITY_STUDY.md's table as pre-M1 | P2 | Done. Added dated-snapshot banners to `docs/STATUS_REVIEW.md` and `docs/FLEXIBILITY_STUDY.md` | Working tree over 6abd5a9 |
| 10.3 | Add TitleBar, StatusBar, SegmentedControl and the LoadingOverlay additions to the roadmap; update Milestone A wording, which still describes pre-M1 work | P1 | Done. ROADMAP.md "Plan from here" (Steps 0–5) replaces Milestone A and lists these items | Working tree over 8d75881 |
| 10.4 | Write the signal rule from 1.8 into AGENTS.md | P2 | Done. AGENTS.md documents state and user-action signal semantics | Phase 0 over 8d75881 |
| 10.5 | A gallery page per component showing every state (part of the definition of done; keep it) | — | Ongoing | 8d75881 |
| 10.6 | Decide on going public before building a docs site, CLI or MCP server | P3 | Open | 8d75881 |
