---
name: vgforma-data
description: Develop VGForma UI data providers, virtualized views, proxy models, selection, delegates and asynchronous loading.
---

# Model and view work

Read [AGENTS.md](../../../AGENTS.md). Start with `src/vgforma_ui/data/provider.py`,
`src/vgforma_ui/data/list_view.py` and `tests/widget/test_virtual_list.py`.

- Keep storage and business queries behind provider interfaces. The current synchronous
  provider is for fast sources. If adding slow sources, schedule worker work outside the
  GUI thread, reject stale results after reset or cancellation and apply batches on the GUI thread.
- Resolve current, selected and activated items through the displayed index's forwarded
  roles. Proxy rows can differ from source rows. Use stable IDs for selection restoration.
  Test chained sorting and filtering, invalid indexes, empty results and resets.
- Use Qt model notifications and `QAbstractItemModelTester`. Check known and unknown totals,
  partial final pages and repeated fetch attempts. Paint visible items with delegates.
  Keep row backgrounds and focus outlines inset and rounded without changing the item geometry.
- For large data, measure loaded rows, retained memory and scrolling separately. Lazy fetch
  alone does not guarantee bounded memory. For image work, decode to QImage in workers,
  create QPixmap on the GUI thread and bound caches by decoded size.
