# VGForma UI component feasibility study

16 December 2026 · Proposal for review against the working tree · No change to release commitments

**Implementation update.** Icon, IconButton and NavigationView are now available in the gallery
with the native window frame. See the [roadmap](ROADMAP.md) for remaining work.
The table below records the original feasibility assessment and its acceptance criteria.
Prototype cancellable requests before AutoSuggestBox. The first large-data milestone is a responsive
collection browser that survives quick filter changes, scrolls and cancellation. Keep custom chrome
independent of that milestone.

## Evidence and scope

Checked [public exports](../src/vgforma_ui/__init__.py), the implementation, [tests](../tests/widget),
[unreleased changes](../CHANGELOG.md), [roadmap](ROADMAP.md) and [specification](SPECIFICATION.md).
The roadmap contains some historical backlog entries. Recheck the working tree before starting a ticket.

- The local PySide6 6.12.1 environment passed 102 tests. A small original SVG rendered to transparent
  images at 16, 24 and 32 physical pixels. An accessibility announcement event could be constructed.
  These are feasibility checks. Narrator, Windows Snap and mixed-monitor behavior need desktop testing.
- Keep Switch, Slider, ComboBox, SettingsExpander, AccentPicker, Card, TextInput, FormField,
  Button, VirtualList and existing layout helpers. System mode already tracks light/dark changes.
  Existing system mode, manual accents and frame Mica cover different concerns.
- A checkable gallery button, a button spinner or a Qt tooltip call is an example of behavior.
  None provides the complete reusable navigation, progress or tooltip contract.
- Every row below covers one requested group. **Build** means a new public capability.
  **Extend** means existing work covers part of the request. **Compose** means use shared parts
  or one component with variants. **Platform** means isolate the feature behind a capability check.
  **Verify** means a quality check. All proposed names are provisional.

## Tier 1 · Everyday controls

| Requested group | Decision | Implementation and first acceptance check |
|---|---|---|
| Icon + IconButton | Implemented | Original vector paths with QIcon interop, current theme, disabled state, high DPI and RTL direction metadata. Require a nonempty accessible name. Test Space, focus and exactly one activation. |
| NavigationView | Implemented | One sidebar with expanded and compact modes, labelled sections, footer and stable route IDs. Reuse the gallery stack. Preserve page state and keyboard access when collapsed. |
| ContentDialog / ConfirmDialog | Compose | QDialog with title, arbitrary content and explicit action roles. Confirmation adds a matching-text requirement. Escape cancels, focus returns and Enter cannot trigger an unconfirmed destructive action. |
| InfoBar | Build | Inline severity icon, message, optional action and dismiss button. Test wrapping, action focus and a non-colour status cue. |
| Toast | Build | Per-window bounded queue. Announce once, pause dismissal on focus or hover, keep essential actions available elsewhere and remove timers on close. |
| ProgressBar + ProgressRing | Build | Share progress range, value and indeterminate semantics. Use QProgressBar as the native baseline. Show static busy text under reduced motion. Verify accessible values. |
| LoadingOverlay | Compose | Cover only the target panel, block input to its content, retain accessible Cancel and restore focus. Cancel requests work to stop. Dismiss after acknowledgement or completion. |
| Checkbox, RadioGroup | Implemented | QCheckBox supports mixed state. Use QButtonGroup and QRadioButton for mutually exclusive choices with stable IDs. Test arrow navigation and programmatic changes. Keep Switch binary. |
| SettingsCard / SettingsExpander | Extend | [SettingsExpander](../src/vgforma_ui/components/settings.py) already animates, reverses and restores focus. Add a shared SettingsRow with icon, title, description and trailing QWidget. Compose Card around it and reuse it for expandable headers. |
| Tooltip | Implemented | Shared delayed help on hover and keyboard focus. Dismiss with Escape, hide on owner destruction and constrain placement to the active screen. Keep the accessible name independent. |

## Tier 2 · Desktop interactions

| Requested group | Decision | Implementation and first acceptance check |
|---|---|---|
| TitleBar / custom frame | Platform | Preserve native minimize, maximize, drag, system menu and Snap initially. Prototype optional custom chrome separately. Include restore, resizing, system menu, Win+Z, mixed DPI and fallback. |
| TabView | Build | QTabBar plus page stack. Stable document IDs, reordering, add action, close veto for unsaved changes, predictable focus after close. |
| CommandBar / Toolbar | Compose | Share QAction instances with menus and shortcuts. Move lower-priority commands into overflow as width shrinks. No duplicate connections or disappearance of checked state. |
| Menu / ContextMenu / MenuFlyout | Compose | Use one QMenu family for context and anchored presentations. Include shortcuts, checks, submenus, disabled state and keyboard dismissal. |
| AutoSuggestBox / SearchBox | Extend | Start with [TextInput](../src/vgforma_ui/components/text_input.py). Debounce completed input, support IME composition, discard late results, handle Escape and emit one accepted item ID. |
| NumberBox | Build | Start with QSpinBox or QDoubleSpinBox for locale, range and stepping. Optional arithmetic later with a bounded expression grammar, explicit errors and no Python evaluation. |
| Expander / Accordion | Extend | Extract reusable disclosure behavior from SettingsExpander only when a second layout needs it. Accordion coordinates expanded panels. Preserve focus and support reduced motion. |
| BreadcrumbBar | Build | Store segment IDs independently of labels. Overflow intermediate segments into the shared menu. Preserve root, current segment and keyboard access. |
| Badge / InfoBadge | Compose | One text/count indicator with capped display and full accessible count. Integrate into navigation without changing row height. |
| SegmentedControl | Compose | Exclusive checkable buttons with arrow keys and one visible selection. Test 2–5 choices, long translations and RTL. |
| TeachingTip | Compose | Build after anchored popups. Add heading, optional action, dismissal and focus return. Store onboarding completion in the host. |
| Flyout / Popover | Build | One anchor-placement and dismissal implementation for arbitrary content. Flip near screen edges and handle focus changes, nested Escape and owner destruction. |
| SplitView / SplitPane | Compose | QSplitter with optional host-owned settings. Validate saved layout against current panes, minimums and available space. |
| EmptyState | Compose | Optional icon or illustration, heading, message and one action. Distinguish empty collection, no matches and failure. |
| Skeleton | Compose | Match final layout, avoid one timer per cell, disable shimmer under reduced motion and expose a single loading status. |

## Tier 3 · Large data and media

| Requested group | Decision | Implementation and first acceptance check |
|---|---|---|
| VirtualGrid | Build | Icon-mode QListView and delegate. Request visible thumbnails first, cancel obsolete work, bound cache by decoded bytes and restore selection by ID. Benchmark below. |
| Async data provider | Extend early | Keep the [synchronous protocol](../src/vgforma_ui/data/provider.py). Add an asynchronous adapter with query generation, bounded concurrency, cancellation, retry and GUI-thread model notifications. |
| DataGrid / Table | Build | One QTableView accepting external models and proxies. Support column moves, sorting, edits, clipboard and selection. Remote ordering belongs to the provider when only part of a result set is loaded. |
| TreeView | Build | QTreeView with lazy child fetch, explicit tri-state policy, retry and stable expansion IDs. Exercise unloaded descendants and cancellation on collapse. |
| ImageViewer | Build | Use QGraphicsView or a measured equivalent. Unify wheel, pinch and keyboard zoom, fit, pan and 1:1. Define image-pixel behavior on high DPI. |
| CompareViewer | Compose | Two ImageViewer instances with optional shared zoom and normalized centre. Avoid feedback loops across unequal image sizes. |
| DropZone | Build | Filter MIME types, paths and item counts. Clearly indicate acceptance. Emit candidates to the host and offer a keyboard file chooser. |
| PropertyGrid | Compose | Group typed editors using delegates over a tree model. Validate before commit, allow Escape to revert and let the application own undo. |
| FilterBar + Chips | Compose | Stable filter IDs, removable chips, Clear all and predictable focus after removal. Emit one consolidated filter change per action. |
| Pagination | Build | Separate known totals from cursor pagination. Disable pending transitions and ignore responses from old queries. |
| StatCard / Sparkline | Compose | Reuse Card and Text with an optional lightweight trend painter and accessible text summary. Keep chart dependencies out of core. |

### Data milestone for VGLense

[LazyListModel.fetchMore](../src/vgforma_ui/data/list_view.py) currently fetches synchronously
and extends a retained list. The 100k virtual list example demonstrates lazy population. It does
not establish random access, background fetching or bounded retention after long scrolling.

1. Create a synthetic provider that returns pages out of order, sometimes fails and can finish
   after cancellation. Apply results only if their query generation still matches. Test destruction
   while work is pending and enforce bounds on queued requests as well as active workers.
2. For known totals, use indexed pages with placeholders and eviction. For unknown totals, specify
   cursor history and retention separately. Keep selection and scroll anchor independent of row positions.
3. Decode into QImage off-thread. Create QPixmap on the GUI thread. Include item version, request size
   and device pixel ratio in cache keys. Measure decoded cache, in-flight buffers and total process memory separately.
4. Use the specification's initial targets of 100,000 synthetic records, a 128 MiB decoded thumbnail
   cache and p95 scroll frame time under 32 ms. Record hardware and cold/warm runs. Exercise rapid
   search, jumping far ahead, returning after eviction, resizing and changing monitors.

## Tier 4 · Windows integration

| Requested group | Decision | Implementation and first acceptance check |
|---|---|---|
| Windows accent and theme sync | Extend | [ThemeManager](../src/vgforma_ui/theme/manager.py) already listens for colour scheme changes. Add opt-in live system accent with contrast checks. Preserve an explicit manual accent and restore the preset on reset. |
| High contrast | Platform | Prefer operating-system colours, visible boundaries and explicit status shapes. Test live switching and restoration. Feature-detect Qt contrast hints and provide a fallback for older supported Qt versions. |
| Taskbar progress | Platform | Map the shared progress state to Windows taskbar progress per window. Clear state on completion, cancellation and failure. No dependency on VGLense helpers. |
| System tray | Platform | QSystemTrayIcon plus shared actions and menu. Check availability before offering minimize-to-tray. Keep a recovery path if the tray disappears. |
| Native notifications | Platform | Separate OS delivery and activation from in-app Toast. Test packaging identity, disabled notifications and activation after restart. Retain in-app history for important outcomes. |
| Shortcuts / command palette | Compose | Share QAction IDs, scopes and enabled states. Add conflict detection and Ctrl+K search after command infrastructure. Avoid taking over text editing shortcuts. |
| Window state persistence | Build | Accept caller-provided settings and stable keys. Restore geometry, maximized state and splitters. Clamp offscreen positions after monitor removal and handle invalid data. |
| DPI and multi-monitor checks | Verify throughout | Move live windows and popups between 100%, 150% and 200% screens. Check icons, hit targets, geometry restoration, text clipping and cache invalidation. |

## Recommended dependency order

| Stage | Scope | Demonstration before expansion |
|---|---|---|
| 1 | Original icon set, Icon, IconButton, accessible help and shared actions | Themed toolbar with labelled actions and crisp icons in the gallery |
| 2 | NavigationView, compact rail, settings footer and native frame | Collapse and reopen navigation without losing page state. Evaluate custom TitleBar separately |
| 3 | Dialogs, InfoBar, Toast, progress and LoadingOverlay | Simulated export with cancel, failure, retry and accessible completion |
| 4 | Checkbox, RadioGroup and SettingsRow composed with Card and SettingsExpander | Existing Appearance page uses the shared settings layout |
| 5 | Menus, CommandBar, popup positioning, NumberBox and search | Narrow toolbar overflows correctly. A slower old search cannot replace a newer result |
| 6 | Async paging, VirtualGrid, FilterBar and EmptyState | Synthetic 100k collection browser with measured memory and responsiveness |
| 7 | TabView, BreadcrumbBar, SplitView, DataGrid and persistence | Reopen a multi-pane workspace after a monitor is removed |

Start the cancellation prototype alongside stage 2 so stage 5 can reuse it. Keep optional media,
advanced editors, decorative feedback and Windows integrations independently schedulable.
Existing date and time picker plans remain in the specification. Reuse common popup and keyboard
behavior when they enter development. For each component follow [the repository checklist](../AGENTS.md).

## Technical references and decisions

- [Qt icons](https://doc.qt.io/qt-6/qicon.html) and [SVG rendering](https://doc.qt.io/qt-6/qsvgrenderer.html).
  Use original artwork under the current independent-work rule. The upstream
  [Fluent System Icons licence](https://github.com/microsoft/fluentui-system-icons/blob/main/LICENSE)
  is useful for evaluating a future alternative. Importing assets would require reconciling the repository rule and recording provenance first.
- [Microsoft Snap Layouts](https://learn.microsoft.com/en-us/windows/apps/desktop/modernize/ui/apply-snap-layout-menu).
  Custom maximize handling requires native hit testing. Test narrow widths and actual Windows interactions.
  [Existing Mica support](../src/vgforma_ui/backdrop.py) requests frame material only.
- [Qt accessibility announcements](https://doc.qt.io/qt-6/qaccessibleannouncementevent.html) and
  [contrast preferences](https://doc.qt.io/qt-6/qaccessibilityhints.html). Contrast hints arrived in Qt 6.10.
  The declared Qt lower bound is 6.8. Check runtime capabilities before using newer APIs.
- [Qt model thread safety](https://doc.qt.io/qt-6/qabstractitemmodel.html#thread-safety),
  [system tray](https://doc.qt.io/qt-6/qsystemtrayicon.html) and
  [Windows taskbar progress](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/nf-shobjidl_core-itaskbarlist3-setprogressvalue).
  Keep platform behavior optional and test on the target OS.
