# SettingsSection

Issue: 4.39 · Status: agreed · Spec written at commit: e30de50

## Purpose
One section of a settings screen: a heading, then a card holding related rows with hairlines between them. It is
most of the catalog app's Settings screen. Not for a single standalone setting (SettingsCard) or a collapsible group
(SettingsExpander, which can contain a section with `card=False`).

## Qt base
A `QWidget` holding a heading and a `QFrame` that paints the card and the hairlines. Rows are ordinary `SettingsRow`
widgets with their native controls.

## Anatomy
```
Heading
+--------------------------------------------------+
| [tile]  Title                          [control] |
|         Description                              |
|         ---------------------------------------- |   hairline starts under the text
| [tile]  Title                          [control] |
+--------------------------------------------------+
```

## Variants and sizes
`card=True` (default) draws the surface and border. `card=False` draws only the hairlines, for use inside another
surface. Rows follow density through spacing tokens.

## States
Not interactive itself. A hidden row takes its hairline with it. Controls show their own states.

## Tokens
`ThemeSnapshot.control("settings_section")`: background, border, separator; radius, border width, separator width,
heading gap, row padding, and for icon tiles the tile colours, opacity, size, radius and icon size.

## API
```python
SettingsSection(*rows, title="", card=True, parent=None)
section.add(row)                     # a SettingsRow
section.title() / set_title(text)

SettingsRow(title, control, parent=None, *, description="", icon=None, icon_style="plain")   # or "tile"
row.description() / set_description(text)

Switch(text, parent=None, *, checked=False, state_text=False)   # state_text: show On / Off, text is the name
SegmentedControl(label, parent=None, *, equal_widths=False)     # every item as wide as the widest
```
- `TypeError` if something other than a `SettingsRow` is added. `ValueError` for `icon_style="tile"` without a named
  icon, or an unknown style.

## Keyboard and screen reader
Nothing of its own: Tab moves through the rows' controls. A switch with `state_text` is named by its text, not by
"On" or "Off".

## Layout and text
Descriptions wrap. An empty description takes no space. Right-to-left mirrors rows and hairline insets.

## Gallery page
"Settings example": a full settings screen with tabs, built only from library components and sample data.

## Tests
Hairline count with hidden rows, row padding surviving theme changes, tile painting, live descriptions, switch state
text and stable width, equal tab widths, and the example screen's tab switching and dependent controls.

## Open questions
None.
