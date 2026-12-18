# Async data and VirtualGrid

Issues: 5.1, then 5.2 (with 4.48 folded in) · Status: 5.1 agreed, 5.2 outline · Spec written at commit: 417bf12

## Purpose

Let the catalog app's Search and Browse screens run on library parts with their real catalog (about 100,000 images, queries
that can take hundreds of milliseconds). `VirtualList` fetches on the GUI thread today, so a slow source freezes the
window.

## Order

1. **5.1 Async provider.** `VirtualList` accepts a provider that fetches in the background. This document specifies it.
2. **5.2 VirtualGrid.** Painted image tiles on the same model. Outline below; full spec before it is coded.
3. **Pilot** against the catalog app's real catalog, on a branch there, before the API is called stable.

## 5.1 API

```python
class DesignSource:
    def fetch_page(self, offset: int, limit: int, cancel: CancelToken) -> PageResult:   # runs on a worker thread
        rows = db.query(self.text, offset, limit)
        return PageResult([ListItem(r.id, r.name) for r in rows], total=None)

view = VirtualList(DesignSource())
view.loading_changed.connect(spinner.setVisible)
view.load_failed.connect(show_error)          # the exception
view.set_provider(DesignSource(new_text))     # a new query: the old one is cancelled
```

- `AsyncListProvider`: a protocol with one method, `fetch_page(offset, limit, cancel) -> PageResult`. An object with
  `fetch_page` is fetched in the background; an object with only `total` / `fetch` stays synchronous, unchanged.
- `PageResult(items, total=None)`: the list ends at a page shorter than `limit`, or when `total` rows have arrived.
- `CancelToken`: `cancelled` is true once nobody wants the result. `wait(seconds)` sleeps but returns early, with
  True, on cancellation.
- `VirtualList` and `LazyListModel`: `is_loading()`, `error()`, `retry()`, and the state signals
  `loading_changed(bool)` and `load_failed(object)`.
- `total()` and `total_changed(object)`: how many rows there are in all, loaded or not. None until known: it comes from
  the first page that carries a `total`, or from the number of rows loaded once the list has ended. A new provider
  resets it to None. A failure leaves it as it was.
- `VirtualList.set_empty_widget(widget)`: the widget covers the list only when `total()` is 0, nothing is loading and
  there is no error, so it never flashes during a query or stands in for a failure. The view owns it; replacing it or
  passing None deletes the old one, unless the new widget contains it.

## Behaviour

- `fetch_page` never runs on the GUI thread. Rows are inserted on the GUI thread. Worker threads touch no Qt object:
  they put results in a queue that the model drains.
- One request per model is current. Scrolling does not start a second while it runs.
- `set_provider` cancels the current request and clears the rows. A result from a cancelled request is dropped, even
  if the provider ignored the token and finished.
- A provider that ignores cancellation does not hold up the next query: one superseded request may still be running
  alongside the current one. At most two run at once; further provider changes wait and only the newest is fetched.
  Providers must therefore tolerate two calls overlapping.
- An exception stops fetching, keeps the rows already loaded and emits `load_failed` once. `retry()` asks for the same
  page again. A new provider clears the error.
- Destroying the view cancels its request.

## What it does not do

- No loading or error artwork. The app decides, with `ProgressRing`, `EmptyState` or `InfoBar`.
- No timeout: that belongs to the provider.
- No row eviction (5.4).

## Tests

Off-thread fetch; GUI thread not blocked; stale results dropped with and without a cooperative provider; rapid provider
changes; no duplicate requests; known and unknown totals; failure, kept rows and retry; destruction mid-request;
`QAbstractItemModelTester`; synchronous providers unchanged.

## Gallery

"Async list": 100,000 rows behind a simulated 400 ms delay, with a filter box, a loading line and a switch that makes
the next request fail.

## 5.2 VirtualGrid, outline

Known requirements, from reading the catalog app's current grid. To be turned into a full spec when 5.1 is in.

- Painted tiles: thumbnail, title, caption, up to two badges; tile width is a preference and columns fill the row.
- The app supplies the decoder (Catalog app renders 3D files); it returns a `QImage` on a worker thread.
- Decodes for tiles that scrolled away are cancelled, and visible tiles go first. the catalog app's grid does neither today.
- The thumbnail cache belongs to the grid and is bounded in bytes. Not the process-wide `QPixmapCache`.
- Multi-select, Enter to open, Space to preview, context menu, drag out as files, hover actions.
- Done when a 100k-item grid scrolls smoothly and survives fast filter changes, measured (9.5).
