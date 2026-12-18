# VGForma UI flexibility study

> **Dated pre-M1 study:** The gap table in this document reflects the pre-M1 baseline prior to component tokens, per-widget styling (`style=`), named looks, and area styles. See [CUSTOMIZATION.md](CUSTOMIZATION.md) and [ISSUES.md](ISSUES.md) for current status.

16 December 2026 · Architecture review of the working tree · Proposal, no change to release commitments

**Build the extension points before adding many more components.** The theme foundation is solid, but each
component currently offers only the options the library chose for it. Apps can't change or extend those choices
without forking. Every component added before the points below exist will need reworking later.

Read with [the roadmap](ROADMAP.md), which sets priorities, and [the component study](COMPONENT_STUDY.md), which
covers which components to build. This document covers how components should be built so apps can customise
and extend them.

## Evidence and scope

Checked the public exports, every module under `src/vgforma_ui/components`, `styles/qss.py`,
`theme/schema.py`, `theme/tokens.py` and `theme/manager.py`, as of 16 December 2026. Recheck the working tree before
acting on a row: the library is changing quickly.

## Three levels of flexibility

A flexible library supports three levels. VGForma supports the first.

| Level | Meaning | Today |
|---|---|---|
| **Use** | Pick a built-in option: `Button(variant="outline", size="lg")` | Works |
| **Customise** | Change a token, a variant or one instance without forking the library | Mostly missing |
| **Extend** | Add your own variants, tokens, style recipes, icons and item renderers through public APIs | Missing |

## Findings

| Area | What a flexible library allows | VGForma today | Gap |
|---|---|---|---|
| Per-widget appearance | Change one control's colour, radius or shape without touching the theme | Fixed `variant` and `size` options; `Text` has a fixed list of styles | No per-instance `tone=` or `style=` option; no pill / rounded / square shape; no full-width |
| App style overrides | The app's own style sheet can override library rules | The manager adds its block **after** the host style sheet, so at equal specificity the library wins | Apps need more specific selectors. Needs a documented override order or a lower-priority layer |
| Custom tokens | Apps add their own roles (brand gradient, chart colours) and get them validated | The schema rejects unknown colour roles. The role list in `tokens.py` is fixed | A validated custom token space (for example an `x_` prefix or an `extra` group) |
| Component tokens | `button.primary.background` can differ from `accent` | Components read semantic roles directly. Switch, Slider, ComboBox, AccentPicker and SettingsExpander choose token names inside their paint code | A component-token layer between semantic roles and widgets |
| New components from apps | An app or plugin registers styles for its own widget kind | `build_stylesheet()` is one closed function with no registry | `register_recipe(kind, builder)` with the same scoping rules |
| Variants and tones | Apps add variants (`success`, `warning`, `link`, `subtle`) | `BUTTON_VARIANTS` and `TEXT_VARIANTS` are fixed tuples | A variant registry, or variants generated from tone tokens |
| Theme-level style | Presets differ in more than colour | `control_style` (`standard` / `subtle`) is inherited through `extends` | Good start. A single switch will not scale: move these differences into component tokens |
| Typography | Font family, weights, line height and a type ramp per theme | `ThemeSnapshot.font_family` exists but nothing uses it. No weight or line-height tokens | Font tokens and a type ramp |
| Elevation and surfaces | Shadows, gradients, translucent layers, hero panels | None. `set_window_mica` affects the native frame only | Elevation and gradient tokens with a painted-shadow policy (no per-row shadows) |
| Density | Compact / normal / comfortable for data-heavy apps such as business app | Control heights sm / md / lg only | A density setting that scales heights, padding and row heights together |
| Icons | Built-in set, app icon sets, colour follows the theme, several sizes | 24 original line icons, theme-coloured, with `Icon`, `IconButton` and `themed_icon` | Glyphs live in a private `_PATHS` dict: apps can't register icons or a whole icon set |
| Composition | Slots: prefix / suffix in inputs, icon + badge in buttons, actions in card headers | Card has header / footer. TextInput has no prefix or suffix. Button takes one icon | Slot APIs. A search box like the catalog app's needs prefix icon, embedded chip, icon button and action button |
| Custom rendering | Replace how list items look (thumbnails, badges, extra lines) | The VirtualList delegate draws title + subtitle only | A delegate hook or item template API |
| Layout | Grid, wrap / flow, responsive breakpoints, split panes | Row, Column and Page | Grid, FlowLayout, SplitPane, a responsive container |
| State | Loading, read-only, error and selected work the same on every control | Button has loading; TextInput has error | One shared state model and API |
| Motion | Durations and easing per component, reduced motion | Durations from tokens; reduced motion respected | Good. Easing is not a token yet |
| Internationalisation | Translatable strings, right-to-left, locale formats | New controls handle right-to-left. No string goes through Qt translation (for example the "Busy" accessible description in `button.py`) | `QCoreApplication.translate` for every visible or spoken string; `QLocale` for numbers and dates |
| Accessibility | Names, keyboard, focus, high contrast | Strong in the new controls: required labels, keyboard handling, focus rings, checkmarks rather than colour alone | No high-contrast preset; Windows high-contrast mode is not detected |
| Platform | Windows integration with fallbacks | Mica request with a solid fallback | Title bar, Windows accent sync, taskbar progress, notifications |

## Strengths to keep

- Native Qt subclasses, so standard Qt code and signals keep working.
- Validated, inheritable themes that apply in one step or not at all, with JSON paths in errors.
- A scoped style sheet that never restyles the host's other widgets.
- Tokens instead of literal colours and sizes.
- Tested contrast for every preset and accent, reduced motion and right-to-left in the new controls.
- Theme differences inherit through `extends` (`control_style`) instead of depending on a preset's id.

## Recommended foundation work

In this order. Each item lets existing and future components pick up new options without changing their code.

1. **Component token layer.** Theme JSON can set `button.primary.bg`, which defaults to `@accent`. Paint code and
   recipes read component tokens only.
2. **Recipe registry.** Each component registers its style builder. Apps and plugins can add or replace recipes
   under the same `vgf` scoping rules.
3. **Tones.** One shared `tone=` (accent, neutral, success, warning, danger, info) across Button, Badge, Alert,
   Text and ProgressBar, generated from tokens rather than fixed tuples.
4. **Custom tokens** in the schema, validated like built-in ones, for app brand colours, gradients and charts.
5. **Override order.** A documented, tested way for the host style sheet to win over library rules.
6. **Slots and templates.** Prefix and suffix slots, icon slots, list item delegates.
7. **Shared state model.** Loading, error, read-only and selected, with the same API on every control.
8. **Density, typography and elevation tokens.**
9. **Icon registry.** `register_icon(name, path)` and `register_icon_set(...)`, with licence notes required for
   third-party sets.
10. **Translatable strings** everywhere, checked by a test.

## Acceptance checks

The foundation is in place when each of these works with no change to library code:

- An app sets one theme key and every primary button changes colour, while the accent stays the same elsewhere.
- An app adds a `success` button variant and a `brand_gradient` token in its theme JSON, and both validate.
- An app's own style sheet rule changes the radius of one VGForma widget kind.
- An app registers its own icon and uses it in `IconButton` and `themed_icon`.
- An app registers a style recipe for its own widget kind, and theme switches restyle it.
- Switching density to compact shrinks controls, padding and list rows together, with no clipped text.
- The gallery runs with a pseudo-translation and every visible string changes.
