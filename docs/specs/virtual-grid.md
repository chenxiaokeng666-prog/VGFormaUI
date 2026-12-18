# VirtualGrid

Issues: 5.2, with 4.48 as its tile · Status: agreed · Spec written at commit: d8a740b

## Purpose

A grid of image tiles for large result sets: the catalog app's Search and Browse screens, about 100,000 images. It uses the
same providers as `VirtualList`, synchronous or async (see [async-data.md](async-data.md)). For a handful of pictures
with custom widgets on them, a layout of `Card`s is simpler.

## Qt base

`QListView`, left to right with wrapping, uniform grid size and batched layout. Selection, keyboard movement and the
accessible item view come from Qt. Measured before choosing it: 100,000 items lay out in about 6 ms and a page appends
in about 4 ms on the Windows renderer.

## Anatomy

A tile, painted by a delegate: image well (thumbnail or placeholder), badges in the well's top corners, selection mark,
hover actions in its bottom corner, then title and subtitle, one elided line each. All tiles are the same size.

## States

| State | Visual change | Non-colour cue |
|---|---|---|
| hover | tile fill | hover actions appear |
| focus (keyboard) | ring around the tile | the ring |
| selected | tile fill and border | check mark in the well |
| image loading | plain well | "Loading…" |
| image unavailable | plain well | "No preview" |

## API

```python
grid = VirtualGrid(provider, tile_width=200, aspect=1.0, cache_mb=128, decoder=decode_image, multi_select=True)

GridItem(id, title, subtitle="", source=path, badges=(TileBadge("Strong 92%", tone="success"),), file=path, tooltip=path)

grid.item_activated.connect(open_design)                 # Enter or double-click
grid.preview_requested.connect(quick_look)               # Space
grid.context_requested.connect(show_menu)                # (item, global QPoint): right-click or the Menu key
grid.add_hover_action("reveal", "Show in folder", icon="folder")
grid.action_triggered.connect(run_action)                # (key, item)
```

- `GridItem` is a `ListItem` with `source` (any hashable value, handed to the decoder), `badges` and `file` (a path;
  items that have one can be dragged out as files). Optional `tooltip` supplies the tile's full tooltip through Qt
  model roles; an empty value keeps the title/subtitle tooltip. Hover action tooltips take precedence.
  A plain `ListItem` shows as a tile with no preview. The delegate and thumbnail requests read the displayed model's
  item role, so sorting or filtering through a Qt proxy keeps the corresponding picture and tooltip together.
- `TileBadge(text, tone="neutral", corner="end", color="")`: tones are Badge's; corner is `start` or `end`. `color` is
  an opaque `#RRGGBB` for a meaning of the app's own: a solid pill with black or white text, whichever contrasts more.
  High-contrast themes ignore it and use `tone`. The text must carry the meaning; colour alone does not.
- `decoder(source, side, cancel) -> QImage | None` runs on a worker thread and returns an image no larger than needed
  for `side` pixels, or None if there is none. The default, `decode_image`, reads image files with EXIF rotation. An
  app with its own formats wraps it.
- `tile_width` is the narrowest a tile may be; columns share the row. `aspect` is well height / width.
- `tile_width()` / `set_tile_width()`, `reload_thumbnails()`.
- From `VirtualList`, with the same meaning: `set_provider`, `list_model`, `current_item`, `selected_items`,
  `is_loading`, `error`, `retry`, `loading_changed`, `load_failed`, `total`, `total_changed`, `set_empty_widget`,
  `empty_widget`.

## Thumbnails

- Only tiles on screen, then up to one screen ahead, are requested, in that order.
- When the view moves, requests for tiles no longer wanted leave the queue and a running decode gets its token
  cancelled. A hidden grid requests nothing.
- Workers return `QImage`; `QPixmap`s are made on the GUI thread. Workers touch no widget or model.
- The cache belongs to the grid and is bounded by `cache_mb` of decoded pixels, least recently used out first. Tiles
  on screen are never evicted (so a budget smaller than one screen is exceeded by that screen), and prefetch is limited
  to what fits, so a small cache cannot loop.
- A source that returns None or raises is remembered as unavailable until `reload_thumbnails()`.
- Destroying the grid stops its workers.

## Keyboard

Arrows move by tile and by row, Home / End, Page Up / Down, Shift and Ctrl selection with `multi_select`, Enter opens,
Space previews, the Menu key asks for the context menu. Hover actions are a mouse shortcut: the app must offer the same
actions in its context menu.

## Screen reader

Each item's name is its title; its description is the subtitle and the badge texts.

## Tokens

Kind `virtual_grid`: colours from semantic roles, badge tones from the `badge` kind, sizes from spacing, radius and font
metrics.

## Motion

None. Thumbnails appear when they are ready.

## Gallery page

"Virtual grid": 100,000 generated tiles, a tile size slider, badges, multi-select, hover actions and a status line.

## Tests

`tests/widget/test_virtual_grid.py`, and `tests/widget/test_virtual_results.py` for the result count, the empty state
and badge colours. Performance is checked by `tools/grid_benchmark.py` on the Windows renderer, not
by the unit tests.

## Not in this version

Row eviction (5.4), so jumping to the end of 100,000 rows loads the pages in between. Sections or date headers.
Variable tile sizes. Rename in place.
