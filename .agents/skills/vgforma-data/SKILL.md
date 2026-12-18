---
name: vgforma-data
description: Develop VGForma UI data providers, virtualized views, proxy models, selection, delegates and asynchronous loading.
---

# Model and view work

Read [AGENTS.md](../../../AGENTS.md). Start with `src/vgforma_ui/data/provider.py`,
`src/vgforma_ui/data/list_view.py` and `tests/widget/test_virtual_list.py`.

- Keep storage and business queries behind provider interfaces. `ListProvider` is synchronous, for
  fast sources; `AsyncListProvider` is fetched on a worker thread, for slow ones. Its contract is in
  [the async data spec](../../../docs/specs/async-data.md): workers touch no Qt object, stale results
  are dropped and rows are inserted on the GUI thread. `VirtualGrid` adds background thumbnails on the
  same model ([spec](../../../docs/specs/virtual-grid.md)); run `tools/grid_benchmark.py` after changing it.
- Resolve current, selected and activated items through the displayed index's forwarded
  roles. Proxy rows can differ from source rows. Use stable IDs for selection restoration.
  Test chained sorting and filtering, invalid indexes, empty results and resets.
- Use Qt model notifications and `QAbstractItemModelTester`. Check known and unknown totals,
  partial final pages and repeated fetch attempts. Paint visible items with delegates.
  Keep row backgrounds and focus outlines inset and rounded without changing the item geometry.
  The detailed VirtualList template uses fixed-height delegates and the shared thumbnail cache.
  Keep template records as plain data and read them through the displayed index so proxies
  preserve row identity. See [the template spec](../../../docs/specs/virtual-list-templates.md).
- For large data, measure loaded rows, retained memory and scrolling separately. Lazy fetch
  alone does not guarantee bounded memory. For image work, decode to QImage in workers,
  create QPixmap on the GUI thread and bound caches by decoded size.
