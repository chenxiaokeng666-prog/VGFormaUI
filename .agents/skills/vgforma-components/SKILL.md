---
name: vgforma-components
description: Build or modify VGForma UI PySide6 widgets, layouts, icons, animations, keyboard interactions and gallery examples.
---

# Components and interactions

Read the [root instructions](../../../AGENTS.md) and follow the component completion checklist there.
For a new component, start from `docs/COMPONENT_SPEC_TEMPLATE.md`, follow `docs/API_GUIDELINES.md`, and
run `docs/DESIGN_REVIEW_CHECKLIST.md` before marking it Done.

1. Inspect the closest control in `src/vgforma_ui/components/`, its tests and its gallery example.
   Establish the native Qt base, public signal semantics, ownership and keyboard behavior.
   Keep the API usable with ordinary Qt parents, layouts, models and signals.
2. Use `set_props` and `themed` from `components/_base.py`. Use `vgf` for the kind and
   `vgf_` prefixes for new custom properties. Read the theme skill for style changes.
   Use Qt logical units, font metrics and device-aware icons. Keep focus and hover geometry stable.
   Reuse `ICONS` and `themed_icon` for named vectors. Bind shared commands to QAction
   and change checked or disabled state on that action. Preserve host ownership. Use
   NavigationView route keys independently of display labels and keep compact routes accessible.
   Prefer the existing SettingsRow, SettingsCard and TextInput action slots for composition.
   Keep choice input on QCheckBox and QRadioButton so Qt exposes checked and mixed states.
   Tooltip is supplementary help. Give its owner a usable name and verify it keeps focus.
   Translate library-supplied visible and spoken strings. Keep route IDs and signal values
   independent of translations. Exercise compact and comfortable density for new controls.
3. Define the difference between programmatic synchronization and user edits. A slider
   preview can update continuously while expensive work uses `value_committed`. For pickers,
   test selection, cancellation, focus return and duplicate signal prevention.
4. Parent animations to their owner. Keep logical state immediate. Reverse from current
   progress and settle on hide or reduced motion. Check `Switch` and `SettingsExpander`.
   Keep busy states readable without animation. LoadingOverlay is panel-local. Disable only
   wrapped content and keep the overlay visible after Cancel until the caller finishes the job.
   Tasks that finish before the show delay skip the overlay. A revealed overlay holds the
   panel until its minimum display time has elapsed, but `finish()` ends the task at once:
   `is_busy()` is false and the next `begin()` continues on the held overlay.
   Put progress text beside the rail and reserve the same value width for stacked bars.
   Block panel input during the overlay's show delay and stop pending announcements on finish
   or cancellation. Announce meaningful step changes without reading live counts every tick.
5. Exercise keyboard-only operation, accessible names and values, disabled states, long
   labels, RTL and focus visibility. Verify the selected state has a non-colour cue.
   Check both themes and narrow layouts. Use synthetic gallery examples with no system
   or application side effects. Update public exports in `src/vgforma_ui/__init__.py`.
