# Layouts

## Boxes & Grids

- `Row(...)` and `Column(...)` with token-based spacing (`gap=`) and `Spacer()` / `Gap()`
- `Grid(...)` for 2D layouts
- `FlowLayout` for wrapping tag chips and filter bars
- `SplitPane` with state persistence
- `ScrollArea` with thin themed scrollbars

## ResponsiveContainer

`ResponsiveContainer` adapts child visibility across width breakpoints (`xs`, `sm`, `md`, `lg`, `xl`) while never overriding widgets explicitly hidden by your application:

```python
from vgforma_ui import Button, ResponsiveContainer

bar = ResponsiveContainer()
bar.add_widget(Button("Save"), min_breakpoint="xs")
bar.add_widget(Button("Export"), min_breakpoint="md")
```
