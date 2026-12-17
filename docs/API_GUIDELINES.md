# API guidelines

How public classes, functions and signals in VGForma UI are shaped. Several people and AI assistants write
components here; these rules keep the library feeling like one API. They describe the patterns the existing
components already use. Where a component breaks a rule, the rule wins for new work and the exception goes in
[the issue list](ISSUES.md).

Related: the rules and definition of done in [AGENTS.md](../AGENTS.md), the
[customization guide](CUSTOMIZATION.md) for theme documents and extension points, and the
[component spec template](COMPONENT_SPEC_TEMPLATE.md).

## 1. What is public

- Public means: exported from `vgforma_ui/__init__.py` (listed in `__all__`), or a method, property or signal
  of an exported class whose name has no leading underscore.
- Everything else is internal and may change without notice: modules and names starting with `_`,
  `vgforma_ui.gallery`, and helpers not in `__all__`.
- Dynamic Qt properties (`vgf`, `vgf_*`) are styling hooks, not API. Apps read and set state through methods.
- Add a name to `__all__` only when it is finished to the definition of done. Keep `__all__` sorted.

## 2. Classes

- **Subclass the matching Qt widget** and keep its methods, properties and signals working as Qt documents
  them. A `ComboBox` is still a `QComboBox`; code written for Qt must keep working.
- **Names** are plain nouns in PascalCase that describe the control (`ProgressBar`, `LoadingOverlay`,
  `SettingsCard`). No library prefix (`VgfButton`) and no names copied from other widget libraries.
- **One component per concept.** Variations are options (`variant`, `size`, `tone`), not new classes, unless
  the behaviour differs (for example `Checkbox` and `RadioGroup`).

## 3. Constructors

```python
Button(text="", parent=None, *, variant="primary", size="md", icon=None, tone=None, shape="rounded")
```

- **Order:** the one or two arguments that define the control (its text, label, content or items), then
  `parent`, then `*`, then every option as keyword-only.
- `parent` is always accepted and always optional, so the control works in ordinary Qt layouts.
- **Required accessible name.** A control with no visible text takes a required label or `accessible_name`
  and raises `ValueError` when it is empty (see `ComboBox`, `IconButton`).
- **Validate before subscribing.** Check every argument before connecting to the theme manager or creating
  timers, so a failed constructor leaves nothing behind.
- **Defaults are the common case.** A control created with only its required arguments looks right and is
  accessible.

## 4. Options and values

- **Fixed choices are lowercase strings**, validated with `check_choice` from `components/_base.py`, which
  raises `ValueError` naming the allowed values. Examples: `variant="soft"`, `size="sm"`, `tone="danger"`.
  Use a Qt enum instead when Qt already has one for the concept (`Qt.CheckState`, `Qt.Orientation`).
- **Sizes** use `"sm"`, `"md"`, `"lg"` (`SIZES`). Density is a theme setting, never a per-widget option.
- **Units** are in the name: `show_delay_ms`, `minimum_visible_ms`. Lengths are logical pixels.
- **Optional overrides default to `None`**, meaning "use the theme". A value passed to the constructor wins
  over the theme (for example `Tooltip(delay=...)`).
- **No colours, pixel sizes or font names as options.** Appearance comes from the theme. A local look goes
  through a documented hook such as `ButtonAppearance` or a theme recipe.
- **Invalid input raises** `ValueError` (wrong value) or `TypeError` (wrong type) with a message that names the
  argument. Calling a method in the wrong state raises `RuntimeError` (for example `LoadingOverlay.begin()`
  while busy). Never fail silently.

## 5. Methods and properties

- **Getter and setter pairs:** `variant()` / `set_variant(value)`. Booleans read as `is_busy()`,
  `is_compact()`. Keep Qt's own camelCase methods as they are; add new ones in snake_case.
- **Setters are idempotent.** Setting the current value again changes nothing and emits nothing.
- **Setters update everything that depends on the value:** repolish the style (`repolish`), update geometry,
  refresh accessible text. A setter that only stores the value is a bug.
- **Long operations use begin and finish pairs** (`begin()`, `set_step()`, `finish()`), and `finish()` leaves
  the control ready for the next `begin()` straight away.
- **Collections are added through methods** (`add_page`, `add_section`) that validate uniqueness and return
  nothing or the created item, never a private object.

## 6. Signals

The full rule is in the "Signal semantics" section of [AGENTS.md](../AGENTS.md). In short:

- **State signals** are named `<thing>_changed` (`selection_changed`, `expanded_changed`, `compact_changed`).
  They fire whenever the state changes, including through public setters, and not when the value is the same.
- **User-action signals** are named for the action: `value_committed`, `cancel_requested`, `item_activated`.
  They fire only when the user completes the interaction, never from code.
- **Arguments** are stable values: keys, ids, numbers, booleans. Never translated display text. Route and
  option keys stay the same when the language changes.
- Use Qt `Signal`s only; no callbacks in constructors and no custom event bus.

## 7. Ownership and lifetime

- Widgets follow normal Qt parent ownership. The library never keeps a widget alive after its parent deletes it.
- Theme listeners are tied to the widget's lifetime (`themed()`); never connect to the manager with a plain
  function that outlives the widget.
- Timers and animations are children of their owner and stop on hide.
- Widgets and models are used on the GUI thread only. Background work hands results back through signals.

## 8. Text and language

- Every visible or spoken string the library supplies goes through `self.tr()`.
- Strings the app passes in are shown as given; the library never parses or rewrites them.
- Keys, ids and signal values are never translated.

## 9. Documentation and typing

- Every public class has a docstring: what it is for, one usage note that is not obvious, and units for any
  duration or size.
- Full type hints on public signatures. The package ships `py.typed`.
- A public API change updates `CHANGELOG.md`, the README when it shows the API, and the gallery page.

## 10. Changing the API

- The library is pre-1.0 and private, so breaking changes are allowed, but they are the owner's decision
  (see AGENTS.md). Propose them; don't make them on your own.
- A breaking change is listed in `CHANGELOG.md` under the release with a one-line migration note.
- After the first public release: deprecate first. Keep the old name working for at least one minor release,
  emit `DeprecationWarning` naming the replacement, then remove.
