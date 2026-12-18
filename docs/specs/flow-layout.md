# FlowLayout

Issue: 4.36 · Status: built · Spec written at commit: 6abd5a9

## Purpose

Wrap small groups of actions, filters or cards within the available container width. Keep using Row
for one line and VirtualGrid for large collections.

## Qt base and API

```python
FlowLayout(parent=None, *, gap=2, padding=0)
```

A Qt QLayout with height-for-width support. Use Qt's addWidget, itemAt, takeAt, removeWidget and
setContentsMargins methods. Child layouts can be added with addLayout. Gap and padding take the
same theme spacing steps as Row. No custom signals or dependencies.

## Layout and interaction

- Keep insertion order and use the leading edge in both left-to-right and right-to-left layouts.
- Size items from their hints, reducing an oversized item as far as its minimum permits. Keep each
  row as tall as its tallest item. Use a child's height-for-width where supplied.
- Skip explicitly hidden widgets unless their QSizePolicy retains size when hidden. Reflow without
  recreating, reparenting, showing or focusing children. Qt retains ownership and tab order.
- Spacing updates with the theme. The layout has no painted surface, focus, accessible role or
  animation of its own. Child controls retain their keyboard and screen reader behavior.

## Gallery and tests

Show a toolbar at wide and narrow widths, with working focusable controls. Use the same layout in
the Search screen to wrap the file type and minimum-match filters. Cover exact wrap
boundaries, hidden widgets, RTL, removal, theme spacing and nested height-for-width behavior.
