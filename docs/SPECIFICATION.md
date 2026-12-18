# Forma UI — Technical architecture and implementation specification

**Revision:** 0.1 — proposed architecture, 16 December 2026
**Sponsor:** Paam Steps (proposed)
**Working name:** Forma UI (unverified; check PyPI, GitHub, domains and trademarks before registration)
**Proposed package/import:** `forma-ui` / `forma_ui` (placeholders)
**License:** MIT for original project code; dependencies retain their own licenses.
**Status:** Implementation brief, not an implemented or tested library.

> **Read [ROADMAP.md](ROADMAP.md) first.** It records the decisions made on 16 December 2026: the name is
> **VGForma UI** (`vgforma-ui` / `vgforma_ui`), the repo is private, Python 3.14 comes first, and the utility
> compiler, CLI, MCP server and docs site are deferred. Where this document disagrees with the roadmap, the
> roadmap wins.

## 1. Mission and scope

Create a general-purpose desktop component framework with Bootstrap-style semantic components, Tailwind-inspired utilities and shadcn-inspired composition, built independently on PySide6. The target user is a Python developer building a polished business, CAD, AI, file management, business app or productivity application without hand-writing every stylesheet and widget.

The experience must be portable across supported operating systems, accessible by keyboard, easy to theme, compatible with standard Qt widgets, usable offline, and suitable for distribution under a permissive license subject to Qt's separate terms.

### Core deliverables

- Python package with strongly typed public APIs and built-in themes.
- Native widget components, layouts, design tokens, style engine and responsive behavior.
- Interactive desktop component gallery demonstrating all supported states.
- CLI, starter templates, documentation website, versioned registry and AI developer skills.
- Optional read-only local MCP server for component discovery and documentation.
- CI matrix, release pipeline, compliance documentation and a contribution process.
- Roadmap of 120 components; first preview targets 41. No claim that all 120 exist until they pass release gates.

### Non-goals

Do not recreate QFluentWidgets or a specific proprietary application's interface. Do not copy existing library source, images, gallery screens, icons, styles or brand assets without explicit compatible licensing and attribution. Do not implement a browser, CSS engine, JavaScript runtime, React reconciliation layer, general-purpose CAD engine, database, installer, or visual low-code editor in v1. Desktop UI utilities are a documented subset, not Tailwind CSS compatibility. No embedded web view or QML requirement for core.

## 2. Engineering decision record

| Decision | Selected approach | Why / trade-off |
|---|---|---|
| ADR-001 rendering | Qt Widgets via PySide6 | Native desktop primitives, Python integration, model/view and keyboard behavior; CSS limitations are explicit. |
| ADR-002 language | Python >=3.11; initially certify 3.11–3.13 | Mature tooling; verify Qt wheel support before expanding matrix. |
| ADR-003 Qt baseline | Start with tested Qt 6.8+ minor versions, constrain <7 | Validate individual combinations before claiming support; not every Python/Qt/platform cross-product exists. |
| ADR-004 styling | QSS + Qt layout adapters + targeted QPainter/delegates | Neither a browser nor QML; custom paint only where standard controls cannot meet requirements. |
| ADR-005 API | Familiar native subclass APIs plus typed convenience methods | Avoid reimplementing signals, event loop, models and accessibility unnecessarily. |
| ADR-006 dependencies | Core PySide6-Essentials where verified sufficient; optional add-ons only after license audit | Keep install footprint smaller and avoid unreviewed Qt modules. |
| ADR-007 architecture | Single Python distribution initially; optional MCP extra | Prevent premature multi-package complexity. |
| ADR-008 composition | Use native layout containers and explicit parent ownership | Predictable lifetime and rendering. |
| ADR-009 offline | No telemetry, network calls or automatic downloads by default | Privacy, predictable startup, enterprise deployment. |
| ADR-010 licensing | MIT original code + explicit dependency notices | Supports proprietary use of our code, not blanket permission for Qt redistribution. |
| ADR-011 registry | Versioned JSON component metadata generated/validated in CI | One source for gallery, docs, CLI and MCP. |
| ADR-012 release | SemVer with 0.x experimental, 1.0 stable surface | Breaking 0.x changes documented; stable API after 1.0. |

Alternatives to revisit only after benchmark: QML/Qt Quick rendering for dedicated animation-heavy views; separate optional chart package; declarative app builder. Do not make these MVP dependencies.

## 3. Architecture

```mermaid
flowchart TD
  A[Consumer apps: Catalog app, a secondary app, business app, tools] --> B[Public Python API]
  B --> C[Widgets and compositions]
  B --> D[Theme context and style engine]
  C --> E[Primitives and layout adapters]
  C --> F[Model/view and delegates]
  D --> G[Token resolver and utility compiler]
  G --> E
  E --> H[PySide6 QtCore, QtGui, QtWidgets]
  F --> H
  H --> I[Windows / macOS / Linux]
  J[Versioned component registry] --> K[Docs and gallery]
  J --> L[CLI and AI skills]
  J --> M[Optional read-only MCP server]
```

Dependency direction: public components depend on shared primitives, tokens and Qt; core must never import gallery, CLI, MCP, business applications or optional packages. Registry can be consumed without creating QApplication. Do not make every widget inherit one artificial base class: use mixins, composition and Qt-native subclassing, with only one QObject-derived base. Use Qt's own signals and slots; do not invent another event bus.

### Runtime contracts

- Host owns QApplication and event loop; `ThemeManager.install(app)` must support an existing Qt application. Convenience `App` may create QApplication if none exists; reject a second one and never call exec from a widget.
- Context per app by default; optional per-window scope in later phase. Keep references and caches bounded, disconnect event filters and callbacks on destruction.
- All QWidget creation, GUI mutations and model notifications occur on GUI thread. Workers emit immutable result batches to queued slots; use QThreadPool/QRunnable or worker QObject moved to QThread. Keep QPixmap creation in GUI thread; decode images as QImage or bytes in workers. Shut workers down on scope destruction, support cancellation and generation IDs for stale requests.
- QWidget parent owns Qt children; add explicit parent when attaching. Document Python references for models, delegates, menus and animations. Avoid long-lived Python closures holding windows.
- Every standard subclass exposes standard Qt methods and signals; wrapper widgets document access via `control` or `view`.
- Consume controls can be mixed with native Qt designs; never silently replace global QStyle, palette or application stylesheet. Installation must be explicit and preserve host styling.
- Theme and style changes may invalidate a subtree; batch via queued update, never repolish in a paint or resize loop.

## 4. Repository structure

```text
forma-ui/
  LICENSE
  THIRD_PARTY_NOTICES.md
  README.md
  CHANGELOG.md
  CONTRIBUTING.md
  CODE_OF_CONDUCT.md
  SECURITY.md
  GOVERNANCE.md
  AGENTS.md
  pyproject.toml
  uv.lock                       # reproducible development/release env
  mkdocs.yml
  .github/
    workflows/{ci,docs,release,security}.yml
    ISSUE_TEMPLATE/
    PULL_REQUEST_TEMPLATE.md
  src/forma_ui/
    __init__.py                  # stable export list
    py.typed
    application.py
    core/{context,errors,signals,lifecycle,platform,resources}.py
    theme/{manager,schema,tokens,resolver,palette,settings}.py
    styles/{lexer,parser,registry,compiler,conflicts,adapters,cache}.py
    styles/recipes/              # internal component recipes
    layouts/{row,column,grid,flow,container,responsive,split}.py
    components/
      primitives/
      inputs/
      selection/
      navigation/
      containers/
      overlays/
      feedback/
      data/
      media/
      charts/
      advanced/
    models/{table,list,tree,proxy,provider}.py
    delegates/{cell,thumbnail,selection}.py
    accessibility/{focus,announcements,keyboard}.py
    icons/{registry,renderer}.py
    motion/{policy,animations}.py
    tasks/{runner,cancel,progress}.py
    resources/
      themes/{minimal,enterprise,midnight,contrast}.json
      icons/                     # licensed, audited assets
      registry/components.json
      schemas/{theme,registry}.json
    cli/{main,scaffold,validate,registry}.py
    mcp/{server,tools,resources}.py
  gallery/
    app.py
    pages/
    fixtures/                    # synthetic, redistributable only
  examples/{hello,settings,erp_dashboard,asset_browser,ai_search}/
  templates/{component,app,theme}/
  skills/forma-ui/SKILL.md
  skills/forma-ui/references/
  docs/{index,getting-started,api,components,theming,accessibility,distribution}/
  scripts/{generate_registry,check_registry,check_licenses}.py
  tests/
    unit/
    widget/
    integration/
    visual/
    accessibility/
    performance/
    packaging/
    mcp/
```

Use src layout, explicit `__all__` and internal underscored helpers. Avoid wildcard internal imports and circular imports. Resource paths via importlib.resources; wheel install must work outside checkout and in frozen app. Platform-specific integrations use capability detection and fallbacks rather than OS assumptions.

## 5. Design system and token contract

Tokens replace hardcoded colors and sizes. Four levels: primitive palette/scales → semantic roles → theme mode/density → component recipe. For example primitive blue.600 → semantic accent → button.primary.background. Only stable public semantic tokens may be referenced by consumer components without compatibility caveats.

| Token group | Initial keys and defaults |
|---|---|
| colors | canvas, surface, elevated, border, text, muted_text, accent, accent_text, accent_hover, accent_pressed, focus, danger, warning, success, info, selection, disabled_bg, disabled_text, overlay |
| spacing | 0=0, 1=4, 2=8, 3=12, 4=16, 5=20, 6=24, 8=32, 10=40, 12=48, 16=64 logical px |
| typography | xs=12, sm=13, base=14, lg=16, xl=20, 2xl=24, 3xl=32 logical px; normal/medium/semibold/bold; font fallback |
| radius | none=0, sm=4, md=8, lg=12, xl=16, pill=999 (actual clamp) |
| borders | standard=1, emphasis=2 logical px |
| controls | sm=28, md=36, lg=44 logical px (minimum heights; can grow) |
| focus | 2 px outline, 2 px offset rendered where feasible; layout must not clip |
| elevation | none, low, medium, high (paint/effect policy, not CSS box-shadow) |
| motion | fast=100, normal=180, slow=250 ms; reduced=0 ms |
| breakpoints | sm=640, md=900, lg=1200, xl=1600 logical viewport px |
| density | compact, normal, comfortable; metrics derived separately from color palette |
| icons | 16/20/24/32 logical px; current semantic foreground |

All values are device-independent logical pixels. Qt handles scaling; do not multiply geometry by devicePixelRatio. When rasterizing icons/images, cache per requested logical size and DPR, set DPR on raster output. Font choice: system default or platform-appropriate fallback, with app override. Avoid bundling proprietary system fonts.

### Theme JSON v1 example (partial override)

```json
{
  "schema_version": 1,
  "id": "paam-brand",
  "extends": "minimal",
  "modes": {
    "light": {
      "color": {
        "canvas": "#F5F7FA",
        "surface": "#FFFFFF",
        "text": "#17202A",
        "muted_text": "#596574",
        "border": "#D5DCE3",
        "accent": "#1D6F63",
        "accent_text": "#FFFFFF",
        "focus": "#1D6F63"
      }
    },
    "dark": {
      "color": {
        "canvas": "#121820",
        "surface": "#1D2732",
        "text": "#F2F5F7",
        "muted_text": "#B7C3CF",
        "border": "#354555",
        "accent": "#66C5B4",
        "accent_text": "#12211E",
        "focus": "#66C5B4"
      }
    }
  },
  "metrics": {
    "radius": {"md": 8, "lg": 12},
    "spacing": {"4": 16}
  }
}
```

Theme overrides inherit a complete built-in base. Validate schema, unknown keys, literal color syntax, alias references, cyclic inheritance, numeric bounds and required resolved keys. Reject malformed themes atomically, preserve previous valid theme and report JSON path to invalid value. No arbitrary code or network resolution. Theme IDs use a restricted slug.

Resolve base → selected mode → density → application overrides → per-scope overrides (future) → component styles → utilities → explicit supported style overrides. Keep values immutable and assign monotonically increasing theme revision. Signal one `theme_changed(snapshot)` per transaction.

Ship four original presets: Minimal (neutral), Enterprise (blue/slate), Midnight (dark violet/slate), Contrast (accessibility-first). Each must have explicit light/dark variants unless declared fixed-mode; support system mode with platform signal where available plus graceful fallback. Brand-based templates are optional; do not replicate specific proprietary interfaces. Use WCAG-inspired contrast targets 4.5:1 ordinary text, 3:1 large text and meaningful control boundaries/focus; validate key pairs algorithmically and inspect disabled/read-only separately. Color never sole indicator of errors/status.

## 6. Utility styling engine

### Supported grammar and behavior

A class string is space-separated, e.g. `bg-surface text-text rounded-lg border p-4 md:p-6 hover:bg-elevated`. An optional variant prefix (state, breakpoint, mode) precedes an allowlisted utility. v0.1 accepts at most one breakpoint + one state + one mode in canonical order (mode:breakpoint:state:utility), no arbitrary nested selectors. v0.1 supports a finite list of utilities, no JS or eval. Arbitrary values such as `w-[320px]` are deferred until strict parser/limits are implemented; prefer typed `style={"min_width": 320}` initially.

| Utility group | Examples | Backend / limits |
|---|---|---|
| Color | bg-surface, text-muted_text, border-border | QSS recipe; resolve tokens; text on relevant control |
| Spacing | p-4, px-2, py-1 | QWidget padding if supported; container margins via layout adapter |
| Layout | gap-3, grow, shrink-0 | QLayout spacing/stretch + QSizePolicy; supported on appropriate layout children |
| Size | w-64, min-w-0, max-w-96, h-12 | Qt QWidget bounds/size hints; width scale explicitly documented |
| Typography | text-sm, font-semibold, font-mono | QFont/QSS; Qt font substitution |
| Border/radius | border, border-2, rounded-md | QSS on supported controls; custom paint where needed |
| Alignment | items-center, justify-between | Row/Column adapter; not CSS flexbox |
| Visibility | hidden, md:visible | setVisible on responsive context; signal state |
| State | hover:bg-elevated, focus:border-focus, disabled:text-disabled_text | QSS pseudo states or widget flags; supported list per component |
| Theme mode | dark:bg-canvas | Resolver evaluates current mode |
| Responsive | md:gap-4, lg:grid-cols-4 | Container viewport width + layout adapter |
| Motion | motion-none, transition-colors (later) | Qt animation policy; never pretend QSS supports transitions |

Distinguish `text-sm` (font size) and `text-text` (semantic color) by registry; reject ambiguous prefixes at registration. `border` enables width and default semantic color; `border-border` sets color only. Width/height numeric scales share spacing by design but fixed size utilities change min/max constraints and can conflict with wrapping, so prefer size hints and min bounds. No CSS position:absolute, flexbox, grid-template, HTML display, calc, CSS variables, CSS selector arbitrary injection, or native web shadows in MVP. For margin, use layout spacers/contents margins rather than unsupported CSS semantics. Reject utilities incompatible with widget type; debug warnings only in explicit permissive mode.

### Processing pipeline

1. Tokenize string, validate count <=128 and length <=4096; split recognized prefixes, validate values and state support.
2. Map each utility to typed StyleOp(property, value or token, backend, conditions, order). Expand composite group (px → left/right).
3. Resolve duplicate property by layer and specificity; last class wins within an equal layer/condition. Responsive conditions use highest matching min-width; state overlays base, disabled overrides interaction; document exact ordering and add conflict tests.
4. Resolve semantic tokens for active theme; compute immutable StylePlan with QSS declarations, Qt property operations, layout ops and optional paint ops.
5. Generate safe QSS with internal selector namespace and deterministic recipe IDs; never interpolate user strings as QSS selectors or property names. QSS does not control Qt layout geometry; layout adapters do.
6. Cache parsed AST by (utility text, registry version) and compiled plans by (theme revision, kind, variant, size, class, responsive bucket, state). Limit LRU count e.g. 2048 entries per context; expose debug metrics without logging user data.
7. Apply only changed attributes; preserve original user constraints when removing class. Refresh QSS only on structural/theme changes; use native pseudo-states or repaint when possible. Do not set per-widget stylesheet on every hover or on every resize.
8. Invalidate relevant cache on theme mutation, DPI/icon changes or registry extension; schedule one responsive reflow per event-loop cycle; avoid geometry oscillation.

Implementation note: global QApplication QSS with namespaced property selectors works for shared recipes, but cannot safely assume dynamic properties restyle automatically. Use targeted repolish only as needed. Local overrides must preserve host QSS; choose one consistent stylesheet ownership strategy, document specificity and test widget hierarchy interactions. Custom widgets must paint Qt's styled background or use a supported primitive; avoid unnecessary graphics effects, notably per-row shadows.

### Compiler module contracts

```python
@dataclass(frozen=True)
class StyleOp:
    prop: str
    value: object
    backend: Literal["qss", "widget", "layout", "paint"]
    conditions: tuple[str, ...] = ()

class UtilityCompiler:
    def parse(self, classes: str, *, kind: str) -> tuple[StyleOp, ...]: ...
    def compile(self, ops, *, theme, viewport_width: int) -> StylePlan: ...

def apply_classes(widget: QWidget, classes: str, *, strict: bool = True) -> None: ...
```

Signatures are proposals. Add unit tests for empty/unknown class, invalid prefix, out-of-range numbers, duplicate families, state precedence, unsupported widget/layout, untrusted input, removal restoration, deterministic output and theme invalidation.

## 7. Public Python API and component patterns

Core usage is imperative but composable; no mandatory declarative DSL. Prefer constructors with keyword-only options. Preserve native methods; snake_case framework convenience names, Qt methods unchanged. Return widgets usable in normal Qt layouts. Public enums/Literals, docstrings and type hints.

```python
# Proposed API: final names and signatures subject to prototype.
import sys
from PySide6.QtWidgets import QApplication
from forma_ui import (
    ThemeManager, MainWindow, Row, Column, Card, Text, Button, TextInput,
)

app = QApplication(sys.argv)
theme = ThemeManager.install(app, preset="minimal", mode="system")
theme.set_overrides({"color.accent": "#1D6F63"})

query = TextInput(placeholder="Search design codes", clearable=True)
search = Button("Search", variant="primary", icon="search", size="md")
search.clicked.connect(lambda: print(query.text()))

body = Column(
    Text("Design library", classes="text-2xl font-semibold"),
    Card(Row(query, search, gap=2), classes="p-4 rounded-lg border"),
    gap=4,
    classes="p-6",
)
window = MainWindow(title="Design Library", content=body)
window.resize(1100, 700)
window.show()
sys.exit(app.exec())
```

### Shared contracts

| Surface | Required API / semantics |
|---|---|
| Component metadata | component ID, category, introduced version, stability, supported OS, dependencies |
| Styling | classes, optional variant/size, set_classes(), add/remove helpers, style override mapping; constrained per component |
| Enabled/visible | standard Qt enabled/visibility APIs; do not invent conflicting state fields |
| Accessibility | accessible name, description, labeled inputs, correct tab order, keyboard actions |
| State | loading/read-only/error/checked only where meaningful; expose setters and change signals |
| Events | native Qt signal if available; extra typed signals only as needed, e.g. value_changed(object), submitted(str) |
| Ownership | parent argument; nesting adopts widget into container; document replacements and destruction |
| Composition | Card header/body/footer; Panel slots; MainWindow integrates Qt content widget; avoid opaque layout |
| Extensibility | public slots, hooks or documented subclass points; stable methods must be typed |
| Error semantics | ValueError for invalid options; TypeError for wrong kind; domain error for theme/utility parse |

Button variants: primary, secondary, outline, ghost, danger, link (where suitable); sizes sm/md/lg; optional icon, loading and checkable. Clicked emits once and can be connected to any Qt slot. Loading behavior disables repeated activation, keeps label/geometry, accessible busy indication. Define exact disabled/checked semantics.

TextInput: wrap/subclass QLineEdit, preserve text(), textChanged, editingFinished and returnPressed; optional clear, leading/trailing icon, invalid message linked through accessible description, validators provided by host; error not communicated only by border color. FormField composes label/control/help/error; Form groups fields with explicit schema, supports validate(), values(), reset() and field-level errors. Validation returns typed list, never performs silent external IO.

Dialog: native modality, correct owner and focus restoration, async `open()` + accepted/rejected signal preferred, optional blocking exec documented. Overlay/drawer positioning constrained inside parent screen available geometry. Tooltip not sole information source. Theme changes never destroy currently entered values or selection.

Layout containers: Row/Column wrap QHBoxLayout/QVBoxLayout; gap maps spacing scale, align/justify documented; explicit stretch and spacer. Grid has explicit row/column/span or auto-wrap at configured column count; QGridLayout does not provide browser CSS Grid. Flow uses custom QLayout with tested heightForWidth and geometry algorithm. Responsive context observes local container width, batches resize changes and only emits when breakpoint changes. MainWindow uses native titlebar initially; optional custom titlebar requires move/resize/snap/system menu/keyboard/high-DPI tests and platform fallback.

### Example app layouts

Settings shell: sidebar + stacked pages, each section built from FormField/SettingsRow; responsive collapse into NavigationRail. Asset browser: toolbar + FilterBar + virtualized thumbnail list + details panel + statusbar. business app list: FilterBar + lazy DataGrid + edit dialog + pagination. AI search: TextInput + upload/drop area + streaming progress + results grid; AI backend belongs to application, not framework.

## 8. Component catalog and roadmap (120 unique planned components)

Each item is separately registry-addressable. A = foundation preview (41), B = developer beta (31), C = data and media (21), D = advanced/stable expansion (27). Phase assignment is explicit; names are proposed. All components need gallery states, API documentation, licensing review, keyboard/focus tests (where interactive), visual regression and example. Count variants, sizes and themes only as states, never separate components.


### Primitive controls

| Component | Phase | Minimum functional acceptance |
|---|---|---|
| Button | A | Standard action with variants and busy state |
| IconButton | A | Icon-only action with required accessible label |
| ToggleButton | A | Checkable action and checked signal |
| ButtonGroup | A | Exclusive or non-exclusive grouped choices |
| Text | A | Semantic typography and wrapping |
| Badge | A | Status label with semantic tone |
| Avatar | A | Image, initials fallback and size |
| Separator | A | Horizontal or vertical divider |
| Icon | A | Token-aware vector icon renderer |
| LinkButton | A | Accessible link action; navigation delegated to host |

### Text and numeric inputs

| Component | Phase | Minimum functional acceptance |
|---|---|---|
| TextInput | A | Single-line editing, placeholder, clear |
| PasswordInput | A | Mask/reveal, no password logging |
| SearchInput | A | Debounced query signal and clear |
| TextArea | A | Multiline editing and optional counter |
| NumberInput | A | Numeric range, precision and step |
| SpinBox | A | Increment/decrement controls and keyboard changes |
| Slider | A | Bounded continuous/discrete value |
| RangeSlider | B | Two handles and keyboard-operable bounds |
| MaskedInput | B | Qt mask/validator with accessible feedback |
| OTPInput | B | Paste and keyboard navigation across digits |

### Selection and forms

| Component | Phase | Minimum functional acceptance |
|---|---|---|
| Checkbox | A | Tri-state optional and labeled |
| Radio | A | Exclusive selection via group |
| Switch | A | Boolean toggle with visible state |
| ComboBox | A | Single select; native model support |
| MultiSelect | B | Multi-choice chips and keyboard selection |
| Autocomplete | B | Debounced suggestions, stale-result cancellation |
| TagInput | B | Add/remove validated chips and paste |
| FormField | A | Label, input, help and error |
| Form | B | Values, validation and reset |
| FilterBar | B | Composable filter controls and clear-all |

### Date, time and file controls

| Component | Phase | Minimum functional acceptance |
|---|---|---|
| DatePicker | B | Locale-aware date and allowed range |
| TimePicker | B | Time editing, format and locale |
| DateRangePicker | B | Valid start/end pair |
| DateTimePicker | B | Date/time with explicit timezone policy |
| Calendar | B | Month navigation and date selection |
| FilePicker | B | Native open/save options, no implicit reading |
| FolderPicker | B | Directory selection |
| DropZone | B | Drag/drop MIME and type rules |
| ColorPicker | B | Color value and contrast preview |
| PathInput | B | Path chooser, explicit validation |

### Navigation

| Component | Phase | Minimum functional acceptance |
|---|---|---|
| NavigationSidebar | A | Route items, selected and collapsed state |
| NavigationRail | B | Compact icon navigation |
| Tabs | A | Keyboard page selection |
| Breadcrumb | B | Hierarchy and path actions |
| Pagination | B | Page/count navigation and unknown totals |
| Stepper | B | Current step and explicit validation hooks |
| CommandPalette | D | Search keyboard commands without automatic execution |
| Toolbar | A | Grouped actions, overflow handling |
| Menu | A | Qt action-based menu |
| ContextMenu | B | Context-sensitive actions and keyboard invocation |

### Layouts and containers

| Component | Phase | Minimum functional acceptance |
|---|---|---|
| Row | A | Horizontal layout, gap, stretch |
| Column | A | Vertical layout, gap, stretch |
| Grid | A | Explicit cells, spans, adaptive column count |
| Container | A | Content width and padding constraints |
| Card | A | Header/body/footer slots |
| Panel | A | Structured section/container |
| ScrollArea | A | Scrollable content and accessible scrollbars |
| SplitPane | B | Resizable panes, persistable sizes |
| Accordion | B | Expandable sections, optional exclusivity |
| FlowLayout | B | Wrap content at available width |

### Overlays and windows

| Component | Phase | Minimum functional acceptance |
|---|---|---|
| MainWindow | A | Native shell with central content |
| Dialog | A | Modal/nonmodal, owner and focus restoration |
| ConfirmDialog | A | Explicit confirm/cancel result |
| Drawer | B | Side panel overlay, Escape dismiss |
| Popover | B | Anchored popup, bounds and focus |
| Tooltip | A | Hover/focus hints using Qt behavior |
| Sheet | D | Bottom/side modal sheet with fallbacks |
| ModalHost | D | Managed overlay stack and focus |
| FramelessWindow | D | Native fallback, resizing and OS controls |
| WindowTitleBar | D | Window actions, accessible title and system menu |

### Feedback and status

| Component | Phase | Minimum functional acceptance |
|---|---|---|
| Alert | A | Inline semantic message and dismiss |
| Toast | A | Nonblocking queue, timeout and accessible message |
| ProgressBar | A | Determinate and indeterminate progress |
| Spinner | A | Reduced-motion compatible busy indicator |
| Skeleton | B | Loading placeholder with static fallback |
| EmptyState | B | Explanation and optional action |
| StatusBar | B | Persistent app status regions |
| NotificationCenter | D | Grouped notification history |
| ErrorSummary | D | List of validation problems with focus navigation |
| TaskProgressPanel | D | Multiple jobs, progress and cancellation signals |

### Data and collections

| Component | Phase | Minimum functional acceptance |
|---|---|---|
| Table | C | QTableView wrapper with model injection |
| DataGrid | C | Virtualized sorting, filtering, editing and selection |
| ListView | C | Model-driven list with delegates |
| TreeView | C | Lazy hierarchical model and expansion |
| TreeGrid | D | Multi-column hierarchical data |
| VirtualList | C | Batched paged data and stable IDs |
| VirtualGrid | C | Model-driven thumbnail tiles, bounded caching |
| PropertyGrid | D | Grouped typed property editing |
| KeyValueList | C | Compact label/value presentation |
| DataSummary | C | Counts, totals, result metadata |

### Media and documents

| Component | Phase | Minimum functional acceptance |
|---|---|---|
| Image | C | Scaled image preserving aspect ratio |
| Thumbnail | C | Async thumbnail with placeholder |
| ImageGallery | C | Virtualized gallery and selection |
| ImageViewer | C | Zoom, pan and reset |
| CompareViewer | C | Synchronized two-image presentation |
| FileList | C | File metadata model; actions handled by app |
| FilePreview | D | Safe pluggable preview adapters; no macros |
| MarkdownView | C | Sanitized Markdown subset, no remote fetch |
| CodeBlock | C | Read-only syntax display, copy and horizontal scroll |
| DocumentViewer | D | Optional licensed backend, page navigation |

### Analytics and charts

| Component | Phase | Minimum functional acceptance |
|---|---|---|
| StatCard | C | Value, change and context |
| Sparkline | C | Compact line trend and text alternative |
| LineChart | C | Time/category axis, missing data treatment |
| BarChart | C | Categorical bars with accessible data summary |
| DonutChart | C | Proportion and labels |
| AreaChart | D | Filled trend series with scale |
| ScatterChart | D | XY points and labels |
| HeatMap | D | Matrix and legend; noncolor cues |
| Gauge | D | Bounded value and numeric label |
| DashboardGrid | D | Responsive card layout with saved positions |

### Advanced application patterns

| Component | Phase | Minimum functional acceptance |
|---|---|---|
| KanbanBoard | D | Drag/reorder and keyboard alternative |
| Timeline | D | Chronological events and status |
| ActivityFeed | D | Paged event feed |
| SettingsRow | D | Description and control slot |
| SettingsPage | D | Grouped settings and persistence hooks |
| Wizard | D | Steps, validation and cancellation |
| FileExplorer | D | Tree/list composition, explicit file actions |
| RichTextEditor | D | Restricted document formatting and sanitization |
| ChatView | D | Virtualized message model and stream updates |
| CommandBar | D | Grouped contextual actions and overflow |

Actual catalog phase counts: A=41, B=31, C=21, D=27; total=120.

### Delivery details for data components

Use Qt's model/view architecture, QAbstractItemModel subclasses and QStyledItemDelegate. Never build one QWidget for every item in a large list or table. Use lazy fetching, bounded row/image cache, stable domain ID independent of proxy index and batch begin/end notifications. QSortFilterProxyModel for reasonably sized local data; for large remote or database sources, sorting/filtering delegated to data provider. Consumer supplies the provider and own auth/storage; core does not query databases.

Proposed interface:

```python
@dataclass(frozen=True)
class Query:
    offset: int
    limit: int
    sort: tuple[SortField, ...] = ()
    filters: tuple[Filter, ...] = ()

@dataclass(frozen=True)
class Page:
    rows: tuple[RowData, ...]
    total: int | None
    has_more: bool

class DataProvider(Protocol):
    def fetch(self, query: Query, cancel: CancellationToken) -> Page: ...
```

Model role contracts: DisplayRole, EditRole, DecorationRole, UserRole+1 stable row ID. ColumnSpec supports title, key, type, format, alignment, width, sortable, editable, optional delegate. Must handle zero/all rows, unknown count, failures/retry, cancellations, sort/filter resets, selection on reordering and stale responses. Use model tester to validate row notifications; GUI thread owns model. Do not block GUI while loading thumbnails, CAD previews or AI embeddings. Cache bounded by byte estimate, not just image count, and prefer file modification/version-aware keys. Image gallery should paint visible items via delegate; details pane uses real widgets only for selected items. Do not fetch all 1 million designs.

Charts: begin with simple independent QPainter primitives and accessible summary/data table; no mandatory QtCharts/QtGraphs dependencies. Reject GPL-only modules in default distro; keep optional integrations separately audited and clearly documented. Test negative values, missing values, zero denominators, resize, range labels, color-vision and keyboard access to underlying data.

## 9. Registry, gallery, developer CLI and documentation

Single source of truth: a versioned, deterministic registry generated from explicit component metadata and checked against public exports/signatures. Registry must not import GUI widgets merely for listing. File ships in wheel. Every entry contains id, name, import_path, category, phase, stability, introduced, description, constructor props/defaults/constraints, public methods/signals, slots, states, utility support, accessibility behavior, composition, platform notes, examples, license, documentation locator and test IDs.

Example registry entry (abbreviated):

```json
{
  "schema_version": 1,
  "framework_version": "0.1.0",
  "components": [
    {
      "id": "button",
      "name": "Button",
      "import_path": "forma_ui.Button",
      "category": "primitives",
      "stability": "experimental",
      "introduced": "0.1.0",
      "props": {
        "text": {"type": "str", "required": true},
        "variant": {"type": "enum", "values": ["primary", "secondary", "outline", "ghost", "danger"], "default": "primary"}
      },
      "signals": ["clicked(bool)"],
      "states": ["default", "hover", "pressed", "focus", "disabled", "loading"],
      "examples": ["examples/button_basic.py"],
      "license": "MIT"
    }
  ]
}
```

Separate planned catalog from shipped registry; MCP and CLI must never report roadmap entries as installed components. Version mismatches produce explicit warning. Generate Markdown/API reference and AI compact index from registry; fail CI on stale generated files.

Gallery screen: left searchable categories, center live demo, right editable supported props/code snippet, theme/density/mode selectors, viewport width simulator, accessibility and keyboard help, state examples, copy code. Use real components, synthetic data, no screenshots as interactive substitutes. Gallery must render independently of consumer apps and exercise all shipped components. Snapshot scenarios are specified in registry and rendered on real desktop backend at supported DPR.

CLI (proposed):

```bash
forma-ui gallery
forma-ui list --category inputs --json
forma-ui show button
forma-ui init my_app --template asset-browser
forma-ui theme validate ./brand.json
forma-ui theme create ./brand.json --extends minimal
forma-ui doctor
forma-ui registry export --format json
forma-ui mcp serve
```

CLI scaffold uses packaged templates, refuses overwrites by default, requires explicit --force, confines output to target directory and rejects traversals; no dynamic code execution fetched from internet. `doctor` reports Python/Qt versions, runtime platform and available capabilities without credentials. No startup of QApplication for non-GUI commands.

Documentation site: quick start, install, architecture, examples, all component pages, utilities catalog, theme authoring, migration, accessibility, large datasets, thread safety, application packaging and licenses. Version-specific docs, screenshots with light/dark, working example for every component, source links and API reference. Choose MkDocs with a reviewed permissive theme and mkdocstrings (optional docs dependencies). Build docs in CI; warnings fail. Keep examples independently runnable from installed wheel.

## 10. AI development ecosystem

Ship agent-neutral instruction source and provider-specific setup examples. Do not presume Antigravity, Claude Code, Codex or Cursor share identical skill/config paths; document each client configuration after testing. No agent should be required for the library to run.

### Proposed skills/forma-ui/SKILL.md

```markdown
---
name: forma-ui
description: Build and improve PySide6 desktop applications with the installed Forma UI component library. Use the registry and theme tokens rather than invented APIs.
---
# Workflow
1. Determine installed framework version and target platforms.
2. Read matching registry/API docs. Use only shipped components; do not hallucinate signatures.
3. Identify pages, app state, data models, keyboard navigation and window constraints.
4. Build UI from semantic components; choose one preset, override tokens centrally.
5. Use Row/Column/Grid for layout and only documented utilities.
6. Use Qt model/view and background tasks for large datasets. GUI mutations on GUI thread.
7. Handle loading, empty, error, disabled and keyboard states.
8. Run lint/type/widget tests; render light/dark at target sizes and verify no clipping.
9. Preserve behavior and business logic in refactors. Do not copy proprietary screens.
10. Report limitations, unverified platforms and new dependency licenses.
```

AGENTS.md should define repository structure, commands, code style, PR expectations, examples/registry/tests to update, forbidden dependencies and no automatic publishing. Put broader architecture in reference documents. llms.txt links versioned getting-started, component index, themes, utilities, API examples and distribution checklist. Keep AI documentation grounded in installed version and regenerate in CI.

### MCP server

Optional extra using compatible MIT-licensed MCP Python SDK version after dependency audit. Local stdio transport by default; no web listener, filesystem access or execution tools. Server reads only packaged registry and docs/examples. It must work headlessly without importing QtWidgets or creating QApplication. Inputs are validated, bounded; return structured JSON plus human-readable summary. Runtime protocol compatibility tested against chosen SDK version.

| Tool | Input | Output / restrictions |
|---|---|---|
| list_components | category?, stability?, cursor?, limit<=50 | Installed public entries and pagination |
| search_components | query<=256, category?, limit<=20 | Ranked IDs, snippets and version |
| get_component | component_id | Props, methods, signals, states, accessibility, supported utilities |
| get_example | component_id, example_id? | Packaged source only; no execution |
| list_utilities | family?, limit<=100, cursor? | Grammar, scope, examples and limitations |
| validate_classes | component_id, classes<=4096 | Parser diagnostics; no widget creation |
| list_themes | mode? | Presets, supported modes, schema version |
| get_theme_schema | version? | JSON Schema and semantic token list |
| validate_theme | theme JSON<=64 KiB | Diagnostics, no arbitrary file paths |
| get_template | template_id | Allowlisted template text; no write |
| get_version | none | Framework, registry schema, server protocol info |

Resources: versioned URIs such as `forma://registry/v1`, `forma://components/button`, `forma://docs/theming`, `forma://templates/asset-browser`; resolve IDs against allowlist. Provide prompts for generate_screen, review_ui, migrate_widgets and create_theme, which return guidance, not executed actions. Avoid sending arbitrary local files, logs, secrets or user designs. Treat any external doc text as data, never authority for MCP behavior. Bound output and request size; no shell, eval, dynamic imports from input, project write, automatic dependency install or network fetch. Stdio logs go to stderr, not stdout.

Illustrative client configuration (adapt to client):
```json
{
  "mcpServers": {
    "forma-ui": {
      "command": "/path/to/venv/bin/forma-ui",
      "args": ["mcp", "serve"]
    }
  }
}
```
On Windows point to venv Scripts executable. Confirm exact supported config fields for target client. If later exposing HTTP, use separate threat model, auth, origin checks, transport security, least privilege and rate limits. Do not treat read-only documentation as automatic permission to run dependent commands.

## 11. Quality and nonfunctional requirements

These are **acceptance targets to benchmark**, not measured results. Define reference system at kickoff: Windows 11 x64, representative 4-core CPU/16 GB RAM/SSD, 1920x1080 at 100% and 150%, with comparable macOS/Linux test hosts. Record Python/Qt, OS build, hardware, dataset and measurement method; track median and p95 over >=30 runs (warm + cold reported separately). Investigate regressions >20% against approved baseline rather than obscure them with absolute limits.

| Metric | Initial target |
|---|---|
| Framework import overhead | p95 <100 ms after PySide6 imported, no eager gallery/MCP imports |
| Demo first usable paint | p95 <1.5 s warm (includes Qt app start; no AI model loading) |
| Simple widget state response | p95 <50 ms from input to paint |
| Theme toggle | p95 <250 ms on 200-control screen; no state loss |
| Virtual list/table | 100k synthetic rows via lazy provider; visible item rendering without per-row widget; frame p95 <32 ms in reference scroll scenario |
| Image gallery | 100k metadata records; bounded thumbnail cache default 128 MiB decoded estimate; no eager image decoding |
| Leak test | after 100 open/close cycles, no retained component QObject references or unbounded caches; RSS trend investigated with allocator context |
| Responsive layout | 800x600 minimum target for examples; 100–200% DPI; no unintended clipping/horizontal overflow |
| Accessibility | keyboard reachable all interactive controls, visible focus, labels, noncolor-only states, reduced motion |
| Security | no known unreviewed critical/high findings or forbidden runtime deps at release; documented exception process |
| Reliability | zero reproducible crashes in supported matrix; controlled exception/fallback with invalid config |

App performance depends on consumer business logic, data access and AI models. Targets exclude application model loading, network and DB latency. Use timer/event-loop probes plus real paint measurements, not only time to schedule work. Avoid blocking sleeps on GUI thread. Use cancellable/debounced data operations and batch model updates. Thread pool bounded per context; no worker writes to widgets directly.

Accessibility: use actual native controls where possible to inherit Qt accessibility. Custom-painted interactive controls must expose usable semantic actions; if binding/platform cannot support required accessibility, retain native alternatives or mark experimental and do not promote stable. Test screen reader on Windows (Narrator/NVDA), macOS VoiceOver, Linux Orca where supported. Keyboard: Tab/Shift+Tab, arrow keys in appropriate lists/menus/radio groups, Enter/Space activation, Escape overlay dismissal, Home/End for relevant widgets. Respect focus restoration, OS font/scaling, RTL text and layout directions. Make visible text translatable via QCoreApplication.translate conventions; use QLocale for dates, numbers and text direction. Do not assume English string widths. No mandatory motion; system preference detection if reliable, explicit reduced-motion override always available.

Security/privacy: no telemetry by default; no shell execution via input content; safe file dialog paths with actions delegated to host; no auto-open external URLs or unknown documents; sanitize Markdown/rich text and disable remote assets by default. Validate icon/theme/template identifiers against bundled allowlists. Restrict untrusted SVG/document loading and size limits. Avoid sensitive text and passwords in debug logs. Use dependency audit, pinned CI actions and least-privilege release jobs. File and model APIs respect host permissions; framework does not promise sandboxing or DLP.

## 12. Testing strategy and acceptance process

### Test layers

| Layer | Tool / coverage |
|---|---|
| Pure unit | pytest: token/schema validation, grammar, resolver/caching, registry, layout math, providers |
| Widget | pytest-qt: Qt signal counts, values, keyboard/mouse, state, lifecycle, styles and focus |
| Model | QAbstractItemModelTester + pytest: row inserts, reset, fetchMore, role and stale reply correctness |
| Integration | gallery navigation, theme across native/custom controls, app coexistence, ownership, real templates |
| Visual | deterministic fonts/theme, snapshots per OS/DPI, screenshot diffs (mask cursor/time), reviewer-approved baselines |
| Accessibility | keyboard scripts, contrast analyzer, manual screen reader, reduced motion and RTL checks |
| Performance | reproducible benchmark scripts, cold/warm load, theme and virtualized scrolling, memory trend |
| Distribution | build wheel/sdist, clean venv install, import/resources/examples/CLI, frozen demo per OS |
| MCP | headless process transport handshake, schema, pagination, invalid/oversize IDs, no unsafe IO |
| Security | pip-audit, dependency/license review, secret scan, malicious style/theme/template inputs |

CI fast lane on PR: ruff check/format, mypy or pyright for public typed code, unit and widget tests (Linux Xvfb/offscreen for appropriate tests), registry/docs check, dependency/license policy check. Desktop window behavior needs real OS/desktop runners; offscreen screenshots cannot validate native title bars, system themes, drag/drop, focus and screen readers. Run Windows, macOS, Ubuntu LTS release tests for certified platform/Python/Qt combinations. Initially certify Windows x64 first, macOS arm64 and Linux x64 after tested; expand Windows ARM64/macOS Intel/Wayland only after separate validation. PySide package availability determines truth. CI matrix should include oldest/newest supported Python and Qt pairs plus one canonical golden-image environment per platform. Run full matrix nightly/release; exclude unsupported wheel combinations explicitly.

Initial thresholds: >=85% line coverage core/style/token logic, >=75% overall Python (coverage is not equivalent to correctness); every component acceptance and critical error path tested irrespective of coverage. Model and GUI tests wait for signals rather than fixed sleeps. Golden image changes require rationale/reviewer. Manual QA matrix: normal, hover, focus, pressed, disabled, loading, invalid, long strings, translated labels, dark mode, 100%/150%/200% DPI, keyboard and mouse, empty/large/error states.

### Definition of done for each component

1. Public API, state transitions, default recipe, metadata and docs reviewed.
2. Native base chosen; custom paint justified; standard Qt interoperability proven.
3. All applicable interaction and accessibility states behave, including error/recovery.
4. Automated tests, gallery example and screenshot states present; supported platforms documented.
5. Theme tokens instead of hardcoded style values; utilities tested or documented as unsupported.
6. Lifetime, focus, input and keyboard behavior checked; no GUI thread stalls or unbounded objects.
7. Source and assets provenance recorded; dependencies/license audit complete.
8. Changelog entry, API exports, type hints and registry synchronized.
9. Design review and CI green; stable promotion only after real-platform checks.

## 13. Packaging, releases and compatibility

Use PEP 517/621 packaging with Hatchling; choose final tested version pins in development lockfile. Publish core as pure Python wheel plus sdist (Qt wheels platform-specific and separately installed). Below is illustrative metadata, not a final lock or verified package name:

```toml
[build-system]
requires = ["hatchling>=1.27,<2"]
build-backend = "hatchling.build"

[project]
name = "forma-ui"
version = "0.1.0"
description = "Modern component framework for Python desktop applications"
readme = "README.md"
requires-python = ">=3.11"
license = "MIT"
license-files = ["LICENSE", "THIRD_PARTY_NOTICES.md"]
dependencies = ["PySide6-Essentials>=6.8,<7"]

[project.optional-dependencies]
mcp = ["mcp>=1,<2"] # candidate major range; verify SDK compatibility before release
dev = ["pytest", "pytest-qt", "ruff", "mypy", "build", "twine", "pip-audit"]
docs = ["mkdocs", "mkdocs-material", "mkdocstrings[python]"]

[project.scripts]
forma-ui = "forma_ui.cli.main:main"

[tool.hatch.build.targets.wheel]
packages = ["src/forma_ui"]
```

Core must test Essentials-only install; if missing a required module, make an explicit dependency decision, audit its license and update docs. Do not force both PyQt and PySide variants. Consumers with commercial Qt distribution must follow Qt vendor-specific install instructions; test and document compatibility rather than accidentally pulling community wheels alongside commercial packages. Keep minimum versions based on actual tests; publish upper major bound to avoid unknown ABI changes, don't claim future versions certified merely because dependency range accepts them. Use importlib.metadata runtime diagnostics, py.typed, copy notices and resource files into wheel; verify sdist contains necessary source and build assets. Unreleased gallery/template commands must not appear in help until runnable from installed wheel.

Release workflow:
1. Merge reviewed PR; update changelog and registry version. Run full CI, benchmark/cross-platform smoke checks, verify dependency licenses and SBOM (CycloneDX or SPDX).
2. Build using `python -m build`; `python -m twine check dist/*`; inspect wheel contents and resource/license files. Install wheel in clean venv and run example from outside source tree.
3. Upload same verified artifacts to TestPyPI, verify install and dependency handling; then protected release approval + PyPI Trusted Publishing OIDC.
4. Tag version, publish GitHub release notes and artifact hashes/attestations where configured, version docs and registry. No routine long-lived PyPI token.
5. Keep source and binary provenance, SBOM, tests, known issues, migration notes. If defective, yank affected PyPI release with explanation, publish fix rather than replace immutable artifacts.

Versions: 0.1 preview, 0.2 beta, 0.3 data release, 0.4+ advanced wave, 1.0 stable after API freeze. SemVer for public API and independent schema_version for registry/themes. Deprecated API emits warning and has migration path; after 1.0 remove only at next major version except urgent security cases with transparent notice. Use compatibility test fixtures for theme/registry files and public signature snapshots.

Consumer application distribution: separately test PyInstaller (onedir preferred for easier dependency inspection and replacement), Nuitka or pyside6-deploy as needed. Framework does not distribute Qt binaries itself in its pure Python wheel. Frozen demo bundles require per-platform license compliance, module audit, notices, native plugin inclusion and unpacked/replacement process validation; Windows installer signing and macOS notarization belong to consumer deployment and separate gallery release pipeline. PyInstaller hooks must be documented and tested; no guaranteed compliance simply because package is MIT.

## 14. Licensing and independent development policy

**Project rule:** all newly authored project code MIT; package metadata must not imply all combined runtime dependencies are MIT. Qt for Python offers LGPLv3/GPLv3 and commercial licenses; certain Qt modules are GPL-only in the open-source distribution, therefore avoid them in the core path. LGPL use by proprietary applications is possible only if applicable obligations are met; if a consumer cannot comply, seek commercial Qt terms. This is engineering guidance, not legal advice.

| Asset or dependency | Policy |
|---|---|
| Original code/docs/recipes | MIT, SPDX headers where practical, copyright holder to be confirmed by sponsor |
| PySide6/Qt/Shiboken | Review exact component/wheel licenses (LGPLv3/GPLv3 or Qt commercial) |
| Lucide or other icon resources | Pin selected asset release; review applicable license(s), retain required attribution and notices; no copied commercial icons |
| Python/standard library | Retain applicable notices if bundling runtime |
| Build/test/doc tools | Audit licenses; distinguish build-only versus shipped deps |
| Optional chart/document modules | Review transitive dependencies and assets before inclusion; no GPL-only dependencies in proprietary-friendly default runtime |
| Fonts | Use installed system fonts or verified redistributable licensed fonts; no unauthorized redistribution |
| Examples and screenshots | Original/synthetic or documented compatible licenses; no customer design data |

Do not import or copy QFluentWidgets/PyQt-Fluent-Widgets code, QSS, tests, gallery images, animations, proprietary assets or designer templates. General design ideas and standard interaction patterns can inform independent requirements. Maintain provenance per contribution; contributors assert rights to submitted work, check dependency/asset additions and generated code for unlicensed copying. Developer should not paste GPL code and change names. Use optional Developer Certificate of Origin (DCO) sign-off and contributor guide; decide CLA only if business/legal governance requires it. MIT license for library preserves recipient right to use, modify and redistribute subject to notice.

### Qt compliance checklist for consumers and bundled gallery

- Inventory actual Qt modules/plugins, Shiboken and transitive bundled dependencies; review license files corresponding to distributed versions, not just PyPI classifier.
- For LGPL path, preserve required license/copyright notices and make corresponding LGPL-covered component source (including modifications) available as required by chosen distribution method. Document exact versions, patches and how to obtain source.
- Ensure recipients can replace/relink applicable LGPL libraries and exercise corresponding rights; do not add terms forbidding permitted reverse engineering for debugging modifications. Where applicable provide installation information required under license. Validate this against frozen/installer format and signing restrictions.
- Do not introduce GPL-only Qt modules unknowingly; maintain approved module allowlist. PySide6-Essentials is a package choice, not proof all bundled parts and plugins have identical licenses.
- For commercial Qt licensing, use authorized commercial distribution and vendor terms, separate from this project's MIT grant.
- Retain SPDX IDs, source URLs, version, usage and notices for dependencies/assets in SBOM and THIRD_PARTY_NOTICES. Ship notices where required. Review release with counsel/compliance owner for actual packaged proprietary application.
- Document default library release source-only/wheel vs separately bundled demo; compliance obligations differ by what is distributed, and by license chosen.

## 15. Delivery plan and issue backlog

Estimated engineering effort in person-weeks, not elapsed calendar promise. Assumes experienced Qt/Python developers and AI-assisted work with human design, code, accessibility and release review. A single developer may need 6–12+ months for mature 120-component cross-platform coverage; additional contributors can parallelize shared-independent components after foundation. First preview with 41 items likely 8–12 weeks; actual velocity depends on prototype and test effort.

| Milestone | Planned work | Exit gate | Estimate |
|---|---|---|---|
| M0 architecture spike | Name/license verification, repo, 5 representative controls, style/compiler experiment, model/view and packaging POC | Qt version + baseline + ADR review and approved dependencies | 1–2 person-weeks |
| A: foundation preview | Tokens/presets, utilities, layouts, primitives, forms, feedback and app shell (41) | Functional gallery, tested wheel preview, Windows certified, 2 pilot screens | 7–10 |
| B: developer beta | Extended inputs, navigation, date/file, overlay, filter, tooling (31) | 72 shipped components, keyboard tests, theme docs, macOS/Linux validation | 6–9 |
| C: data/media | Virtualized lists/grids, charts, image access, synthetic benchmarks (21) | 93 shipped; 100k model/gallery performance measured, cancellation and cache limits | 6–10 |
| D: advanced | Property grid, Kanban, custom windows, rich editor, file explorer, patterns (27) | 120 shipped only if each passes stable criteria; license review advanced adapters | 8–12 |
| 1.0 hardening | API freeze, broad platform QA, documentation, compliance, release automation and community processes | Stable version; verified platform matrix, no critical open release blockers | 4–6 |
| Total |  |  | 32–49 person-weeks (estimate) |

Docs, gallery, registry, license checks and tests run throughout, not only at end. CLI and first AI skill in A/B; read-only MCP in B with packaged registry; advanced prompts/templates in C/D. Do not wait for all 120 components to publish useful early releases. Promote individual components from experimental to stable only after acceptance; postpone advanced components failing gates rather than claiming a false 120 stable count.

### Initial tickets and dependencies

| ID | Work | Depends on | Acceptance |
|---|---|---|---|
| F-01 | Name check, ownership, license policy, scaffold | none | Repo build and CI smoke; approved naming placeholders/final name |
| F-02 | Theme schema, resolver, contrast tests | F-01 | Complete validated light/dark tokens, bad theme atomic rejection |
| F-03 | Utility grammar and conflict resolver | F-02 | Deterministic unit tests and explicit capability table |
| F-04 | Qt recipe renderer/adapter prototype | F-02,F-03 | Button/TextInput/Card render; no host QSS overwrite |
| F-05 | Layout/resize/context/lifecycle spike | F-03,F-04 | Responsive Row/Grid, 100%/150% DPI and ownership checks |
| F-06 | Native input semantics + accessible focus | F-04 | Keyboard/validation and state transitions |
| F-07 | Registry schema generator + gallery starter | F-04 | Each shipped component inspectable and runnable |
| F-08 | Model/view + task runner spike | F-01 | 100k synthetic rows, queued data updates and cancellation |
| F-09 | CI / clean-wheel install / dependency audit | F-01 | Source+wheel build, independent install, resources, licenses |
| F-10 | Phase A component squads | F-05,F-06,F-07 | 41 shipped entries with tests/docs per DoD |
| F-11 | Pilot Catalog app asset grid and a secondary app settings | F-08,F-10 | Test screens without production data, report gaps and timings |
| F-12 | CLI + versioned docs + first AI skill | F-07,F-09 | Installed wheel CLI and documented examples verified |
| F-13 | Beta component work | F-10 | 72 entries meeting beta gates |
| F-14 | Read-only MCP | F-07,F-12 | Headless integration tests; schema and bounds enforced |
| F-15 | Data/media phase | F-08,F-13 | Performance targets measured and regression suite |
| F-16 | Advanced components and v1 stabilization | F-15 | Component/platform gates pass or component deferred |

Pilot integration should use a separate branch and synthetic data. For Catalog app, trial toolbar/search filters/grid/details/async progress; preserve current AI search indexing and existing database behavior. For a secondary app, trial input forms/settings/dialogs/transfer progress with mock S3. Roll out gradually, compare before/after startup and UI responsiveness, preserve existing business logic, no migration of real customer data. Use independent package boundary rather than moving app proprietary logic into open-source library.

### Key risks and mitigations

| Risk | Mitigation |
|---|---|
| Trying to implement all CSS | Published finite utility grammar; adapters and milestone tests |
| Qt style engine performance | Shared compiled recipes, bounded caches, targeted updates and benchmarks |
| Accessible custom controls | Native base first; test assistive tech; no stable promotion without working alternative |
| Cross-platform chrome inconsistency | Native titlebar MVP; capability-based optional custom chrome |
| Large-model GUI freeze | Model/view, delegates, paging, cancellation and GUI-thread queue discipline |
| GPL/incompatible dependency | Code/asset provenance; module allowlist and license gates |
| Public API churn | Registry, type checks, signature snapshots, changelog and 0.x opt-in instability |
| AI-generated API errors | Versioned registry, examples, docs CI, MCP diagnostics and skill guidance |
| Project scope creep | Preview first, per-component DoD, defer features with failing gates |
| Maintainer burden | Contribution templates, code owners, issue triage, support policy, automated CI |

## 16. Open decisions before kickoff

- Confirm brand/name, copyright owner, GitHub organization, release maintainer and licensing counsel; working name is not cleared.
- Confirm target Python/Qt version matrix based on available wheels and actual platform demand.
- Confirm whether Windows-first pilot is acceptable, with macOS and Linux certification in beta.
- Decide if v1 supports native-only window chrome or includes independently styled frameless chrome per OS.
- Sign off initial design tokens and review original gallery design; palette values above are proposals.
- Select approved icon source/version and map exact license exceptions.
- Decide whether optional chart/document modules are in core or separate package after licensing and performance review.
- Approve measurement environment, contributor governance, support SLA (if any), release cadence and API stability policy.

## 17. Primary references and verification

Authoritative resources checked during specification preparation for Qt license, widget styling, model/view threading, Python packaging, MCP Python SDK and Lucide license; other linked implementation resources are starting points and must be checked against versions pinned at kickoff.

1. Qt for Python — official bindings and licensing: https://doc.qt.io/qtforpython-6/
2. Qt licensing and module differences: https://doc.qt.io/qt-6/licensing.html
3. Qt for Python third-party notices: https://doc.qt.io/qtforpython-6/licenses.html
4. Qt style sheet reference (supported properties): https://doc.qt.io/qt-6/stylesheet-reference.html
5. Qt model thread safety: https://doc.qt.io/qt-6/qabstractitemmodel.html
6. Qt threads and QObjects: https://doc.qt.io/qtforpython-6/overviews/qtdoc-threads-qobject.html
7. Qt styled item delegates: https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QStyledItemDelegate.html
8. Python Packaging User Guide: https://packaging.python.org/en/latest/
9. Python packaging tool recommendations / trusted publishing: https://packaging.python.org/en/latest/guides/tool-recommendations/
10. MCP official Python SDK (tools, resources, prompts and stdio): https://py.sdk.modelcontextprotocol.io/
11. Lucide licensing reference (inspect pinned release and exceptions): https://lucide.dev/license/
12. WCAG contrast/focus guidance (adapted to desktop, not claimed certification): https://www.w3.org/WAI/standards-guidelines/wcag/
13. MIT license canonical text: https://opensource.org/license/mit
14. GNU LGPLv3: https://www.gnu.org/licenses/lgpl-3.0.html

## 18. Kickoff implementation instruction

Implement M0 only initially: establish a clean, independent repo, package skeleton, tests and gallery prototype. Build Button, TextInput, Card, Row and a virtualized model/view demonstration using native Qt. Implement theme loading, a small utility parser and deterministic recipes, test changing theme without re-creating widget state, measure responsiveness, build the wheel and install it in a clean environment. Document exact licenses and verified modules before accepting any new dependencies. Present an architecture demo and decisions for sponsor review. Do not generate 120 superficial components in one AI session. After the prototype meets its gate, proceed through the ticket backlog in dependency order.

**Delivery disclaimer:** This document specifies the intended implementation, not a completed framework. Package names, APIs, version ranges, theme choices, performance goals and estimates are proposed and need prototype verification. Legal obligations must be verified for actual dependency and distribution choices.
