# Changelog

## Unreleased

## 0.1.0a2 (2026-12-18)

- Use raw GitHub image URLs in `README.md` for PyPI rendering and soft-fail `macos-latest` runner queue timeouts in CI.

## 0.1.0a1 (2026-12-18)

- Open-source launch readiness: widen `requires-python` to `>=3.11` in `pyproject.toml`, expand CI matrix for Python 3.11–3.14 (Windows) + Ubuntu/macOS offscreen, add `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, and GitHub issue/PR templates, and replace internal app names with neutral examples.

- Complete remaining P2/P3 library features: type ramp `line_heights` & `tabular_numbers` (`2.5`), raised `Card` & `Tooltip` depth (`2.6`, `3.2`), `NavigationRail(edge_to_edge=True)` & animated `NavigationView` collapse/page transitions (`3.4`, `3.6`), `Tooltip` fade + `title`/`shortcut` (`3.5`), built-in kind recipes (`2.7`), unified `easing` tokens (`2.8`), `ThemeScope` (`2.9`), `ResponsiveContainer` (`2.10`), `LazyListModel` row eviction (`5.4`), density-scaled `icon` size/stroke (`6.4`), and Windows `set_window_backdrop`, `send_native_notification`, & `TrayHelper` (`7.5`, `7.7`, `7.8`).
- Show focus rings only on keyboard or programmatic focus (`track_focus_visible` / `has_focus_visible`) so clicking non-text controls (`Slider`, `Switch`, `Checkbox`, `RadioGroup`, `Button`, `IconButton`, `SegmentedControl`, `LinkButton`, `NavigationView`, `NavigationRail`, `SettingsExpander`, `AccentPicker`) no longer draws a focus border.
- Polish `SearchBox` trailing controls (`Button` sizing/vertical centering, themed `Tooltip` on icon actions) and fix `Button.paintEvent` icon rendering when drawing icon+text buttons.

- Add P3 controls: `ColorPicker` (`4.7`), `TagInput` (`4.10`), `TeachingTip` (`4.18`), `Drawer` (`4.23`), `CommandPalette` / `CommandEntry` (`4.31`), `Pagination` & `Stepper` (`4.32`), `PropertyGrid` / `PropertyItem` (`5.9`), and `StatCard` & `Sparkline` (`5.11`).
- Shared state model (`2.4`): unified `error()`/`set_error()`, `is_read_only()`/`set_read_only()`, `is_selected()`/`set_selected()`, and `is_loading()`/`set_loading()` APIs across input, choice, button, and overlay controls.
- Add semantic `tone=` / `set_tone()` to `ProgressBar`, `Text`, and `Icon` (`2.3`), complete `tr()` translation wrapping (`8.1`), and confirm `QLocale` formatting across `NumberBox`, `DatePicker`, and `ProgressBar` (`8.4`).
- Add `Calendar`, `DatePicker`, and `TimePicker` (`4.6`), `CommandBar` with overflow (`4.27`), and `Grid` (`4.35`).
- Add `tools/extract_translations.py` (`8.2`), `TranslationManager` (`8.3`), and dated-snapshot banners in `docs/STATUS_REVIEW.md` and `docs/FLEXIBILITY_STUDY.md` (`10.2`).
- Add `DataGrid` / `ColumnDef` (`5.7`), `TreeView` / `TreeNode` (`5.8`), and `AutoSuggestBox` (`4.5`).
- Add `Expander` (`4.37`), `Flyout` (`4.22`), and `TabView` (`4.28`).
- Add `SplitPane` (`4.34`), `BreadcrumbBar` (`4.29`), and `Skeleton` (`4.17`).
- Add `NumberBox` (`4.4`), `PathInput` / `FilePicker` / `FolderPicker` (`4.8`), and `FilterBar` (`5.10`).
- Quality & CI: add `.github/workflows/ci.yml` for Windows CI (`9.6`), `tools/visual_regression.py` (`9.4`), and `tools/benchmarks.py` (`9.5`).
- Windows integration: `ThemeManager(..., follow_system_accent=True)` / `set_follow_system_accent()` (`7.2`), `TaskbarProgress` (`7.4`), and `WindowState` / `bind_window_state()` (`7.6`).
- Styling Stage 4: support gradient `background` stops, `shadow` (`"none"`, `"sm"`, `"md"`, `"lg"`), `opacity` (`0.0`–`1.0`), and `transition` colour animations across `Card`, `Button`, and `@styleable` widgets.
- `Button` now uses the `icon_gap` theme metric between icon and label (`4.40`).
- `SettingsExpander` accepts `card=False` for a plain disclosure without card chrome (`4.41`).
- Custom `foreground` style overrides now recolour named icons on `NavigationView` routes, neutral `StatusItem`s, and `Menu` actions (`4.45`).
- Add `FileDropTarget` to handle file/folder drag-and-drop on any widget without a visible `DropZone` (`4.49`).
- `IconButton` supports `set_status(label, tone=...)` for an accessible status dot (`4.55`).
- `NavigationView` now moves focus on arrow/Home/End keys and activates routes on Enter or Space, matching `NavigationRail`.
- `VirtualGrid` exposes `set_action_filter()` and `set_drag_filter()` to filter per-tile hover actions and dragged files without subclassing internals.
- `ImageViewer` routes its strings through `QCoreApplication.translate`.
- Add a tooltip to GridItem and let SegmentedControl update an item's label or visibility by key. VirtualGrid
  renders and requests thumbnails from the displayed model so sorted and filtered proxies keep their item identity.

- `ImageViewer` takes `window_keys=True`, `add_widget()` for a widget of your own in its top row, and `set_custom_view()` to show your own view, such as a 3D model, in place of the picture.
- Add CompareViewer for two images, with linked zoom and pan, independent view mode, Fit and actual-size controls.

- Add a detailed template for VirtualList with named icons, background thumbnails, a third text line and status
  badges. Existing providers, models and the default list template continue to work.

- Settings rows and cards can move the control below its text when the row narrows. NavigationView can
  collapse based on its own width and keeps an explicit sidebar choice until that choice is reset.

- Add `FlowLayout`, a Qt layout that wraps actions and cards as their container narrows, with themed spacing,
  height-for-width sizing and right-to-left support.

- Add `ImageViewer`: one picture at a time with zoom, pan, fit, 1:1 and previous / next. Pictures and their neighbours
  are decoded in the background, with an optional preview shown until the full picture is ready. Adds `ViewerItem`.
  `decode_image` reads the full size when `side` is 0.
- `VirtualList` and `VirtualGrid` report how many results there are with `total()` and `total_changed`, and show a
  widget of yours, such as an `EmptyState`, when a query finishes with none (`set_empty_widget()`). `TileBadge` takes
  an optional `color` for meanings the six tones do not cover.
- Add `VirtualGrid`: a grid of image tiles for very large result sets, with badges, multi-select, hover actions and
  dragging files out. Pictures are decoded in the background, only near the screen, into a cache with a memory limit.
  Adds `GridItem`, `TileBadge` and the default decoder `decode_image`.
- `VirtualList` can load from a slow source without freezing the window: give it a provider with
  `fetch_page(offset, limit, cancel)` and pages are fetched in the background. A new provider cancels the old request
  and late results are dropped. Adds `AsyncListProvider`, `PageResult`, `CancelToken`, `loading_changed`,
  `load_failed` and `retry()`.
- Fix `NavigationView.set_header()` deleting the header when called again with the same widget, or with a container
  that wraps it.
- Fix `ComboBox` cutting off its text in themes with taller controls, such as high contrast: it is now as wide as
  what it paints. A `font_size` style override on a ComboBox now takes effect.
- Fix `Slider` drawing its track and handle against one edge: they are now centred, with or without ticks and in both
  orientations, and the handle is grabbed where it is drawn.
- A collapsed `NavigationView` keeps the `UserCard` as its avatar, with the account menu opening beside it. Any header
  or footer widget with a `set_compact(bool)` method can do the same. Focus moves to the sidebar toggle if the focused
  widget hides on collapse.
- `NavigationView` can build app sidebars: counts, badges and labelled status dots on a route, a custom header and
  pinned footer, collapsible sections, and nested routes with optional branch lines. The gallery has three examples.
- Add `NavigationRail`: a narrow column of icon buttons with its own selection, usually beside a `NavigationView`.
- Add `Avatar` (picture or initials) and `UserCard` (the signed-in user, with an optional account menu).
- Fix `NavigationView`: a route reached with the arrow keys is scrolled into view, and the scrolling container is no
  longer an unnamed Tab stop.
- Add `HeroSurface`: the gradient panel of a start screen, with a headline and one word in the accent colour. Flat in
  high contrast.
- The gallery has a working "Search screen" example: the catalog app's search flow built only from public components.
- Add `ScrollArea`: themed scrollbars around any content, vertical, horizontal or both. Overflowing text can be
  scrolled from the keyboard, and `stable_gutter` stops content jumping when the scrollbar appears.
- Add `TextArea`: multi-line text with the TextInput look and an optional character counter. The limit is soft, so
  pasted text is never cut off.
- Add `PasswordInput`: a hidden text field with a keyboard-reachable show/hide button. It hides the text again when
  disabled or off screen.
- Add `DropZone`: take files or folders by drag and drop, a file dialog or the clipboard, filtered by extension and
  count. It says why something was refused, and can take drops over another widget such as the whole window.
- Add `SearchBox`: a search field with a debounced `query_changed`, `search_requested` for Enter and an optional
  Search button, a clear button, and room for a mode chip and icon actions inside the field.
- Every component takes `style=` and `look=`, including inputs, switches, sliders, tabs, menus, dialogs and
  notifications. Checkbox, Switch and RadioGroup labels stay readable on a dark `Card`.
- Add named looks and area styles. `ThemeManager.register_look()` names a set of styles for `look="..."`, and
  `set_area_style()` styles every supported widget inside a container.
- Add per-widget styling to `Button`. A `background` brings matching text, hover and pressed colours unless those
  are given too. `Text` on a styled `Card` follows the card's `foreground`, or turns readable on its background.
- Add per-widget styling to `Card` and `ProgressRing`: `style=` and `set_style_overrides()` change the colours and
  sizes of one widget, with `states` for hover and disabled and `modes.dark` for dark mode.
- Add `ContentDialog`: a themed modal dialog with a message, custom content and up to three buttons.
- Add `ConfirmDialog` for actions that are hard to undo. `danger=True` opens with Cancel focused, and
  `type_to_confirm` requires typing a word before the dialog can be accepted.
- Add `ProgressRing`: circular progress with the same values and motion rules as `ProgressBar`.
- Add `EmptyState`: an icon, a title, an explanation and up to two actions, for a view with nothing in it.
- Add `InfoBar`, an inline message with a tone, an optional action and a close button.
- Add `Toaster` and `Toast`: queued notifications in a corner of a window. They dismiss themselves unless they have
  an action or report an error, and wait while the pointer or focus is on them.
- Add `SettingsSection`: a heading and one card of `SettingsRow`s with hairlines between them. `SettingsRow` gains
  `icon_style="tile"` and `set_description()`, and row descriptions now use the caption text size.
- `Switch` gains `state_text=True`, which shows On or Off and keeps the label as the accessible name.
- `SegmentedControl` gains `equal_widths`.
- `Button` accepts a named icon (`icon="refresh"`), drawn in the label's colour.
- Add a full settings screen to the gallery under Examples, built only from library components.
- Add the `high-contrast` preset. While Windows high contrast is on, `ThemeManager` uses the user's system colours
  and restores the app's theme afterwards; `set_follow_system_contrast(False)` opts out.
- Fix the progress rail being too close to the fill in themes with strong borders.
- Add `TitleBar`: a themed caption for a `QMainWindow` that holds app controls. On Windows moving, resizing, the
  system menu and Snap stay native; elsewhere the native title bar is kept.
- Add `Badge`: state labels and counts as a tinted pill, a solid pill or a dot with text, in six tones.
- NavigationView's scrollbar is slim (6 px) and has its own `navigation_view` tokens: `scrollbar_thickness`,
  `scrollbar_radius`, `scrollbar_margin` and the `scrollbar_*` colours.
- Add `LinkButton`: a button painted as a text link, with optional `http`, `https` or `mailto` URL opening, and
  `StatusBar.add_link()`.
- Add `StatusBar`, a themed `QStatusBar`, and `StatusItem` for icon-and-text entries with tones, eliding text and
  a reserved width for changing counts.
- Add `SegmentedControl`: a themed `QTabBar` for switching views, as a pill track or underlined tabs, with keyed
  items, icons, three sizes and a sliding indicator.
- ComboBox opens its options on the same rounded, shadowed surface as Menu, with screen-edge placement. New
  `combo_box` tokens: `shadow`, `shadow_size`, `anchor_gap`.
- Add `Menu`: a themed `QMenu` with icons, shortcuts, checkable items, submenus and context-menu attachment.
- Fix Tooltip closing when an unrelated window deactivated.
- Button, TextInput and Card resolve through `ThemeSnapshot.control()`. Themes can set per-variant Button state
  colours and metrics, input state colours and heights, and Card spacing. Scrollbars have their own tokens.
- Fix themed Button variants losing a custom foreground on hover, and ComboBox losing hover on a custom background.
- 64 new icons (88 in total) and a cache for parsed icon drawings.
- NavigationView routes use a token for the icon gap and animate the selection marker.
- Add a `code` text variant and the `typography.mono_family` theme key.
- Add an internal shared popup surface for upcoming menus; Tooltip uses the same placement logic.
- Add component tokens for Text variants, Separator thickness and color, and standalone Icon styling.

- Keep the SettingsExpander outline above header and content fills so rounded corners stay continuous.

- Add resolved IconButton, SettingsExpander, AccentPicker and VirtualList component tokens.

- Add NavigationView and Tooltip tokens for colors, state styling, layout and hint timing.

- Add resolved Slider, ProgressBar and LoadingOverlay tokens for color, geometry and timing.

- Add resolved component tokens for ComboBox, Checkbox, RadioGroup and Switch, with a gallery example theme.

- Align ComboBox with input theme tokens and preserve alpha in painted and derived colors.
- Refine radio group headings, library scrollbars and rounded VirtualList interaction states.
- Fix the loading spinner's fallback ink, TextInput size repolish and hover-to-focus Tooltip behavior.
- Move animation control outside progress painting and add a configurable loading overlay minimum display time. `finish()` ends the task at once, so the next
  `begin()` can follow immediately and continues on the overlay still held on screen.

- Declare Python 3.14 support and add a Windows gallery verification entry point for source
  and PyInstaller one-folder builds.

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
