# ImageViewer

Issues: 5.5 · Status: agreed · Spec written at commit: 2c6bda6

## Purpose

Look at one picture closely, and step through a set of them: the preview behind a search result. It is a widget, not a
dialog, so an app can put its own details panel beside it or place it in a window of its own. For a small picture that
only has to be shown, a `QLabel` is simpler.

## Qt base

`QWidget` holding a painted canvas and ordinary library controls (`IconButton`, `Button`, `Text`).

## Anatomy

- Top row: previous, position ("3 of 40"), next; then the app's actions; then zoom out, zoom readout, zoom in, fit, 1:1.
- Canvas: the picture, or a short message when there is none.
- Bottom row: the item's title, and on the other side its pixel size and caption.

## States

| `status()` | Canvas | Bottom row |
|---|---|---|
| `empty` | "No picture" | nothing |
| `loading` | the preview if it has arrived, otherwise "Loading…" | "Loading…" |
| `ready` | the full picture | pixel size, caption |
| `preview` | the preview | "Original not available. Showing the preview." |
| `failed` | "This picture could not be opened" | nothing |

## API

```python
viewer = ImageViewer(decoder=decode_image, cache_mb=256, loop=False)
viewer.set_items([ViewerItem("Ring 1042", source=path, preview=thumb_path, caption="Rings")], index=0)

viewer.current_index(); viewer.current_item(); viewer.set_current_index(3); viewer.next(); viewer.previous()
viewer.zoom(); viewer.set_zoom(2.0); viewer.zoom_in(); viewer.zoom_out(); viewer.fit(); viewer.actual_size()
viewer.is_fitted(); viewer.status(); viewer.picture_size(); viewer.reload()

viewer.add_action("folder", "Show in folder", icon="folder")
viewer.action_triggered.connect(run_action)      # (key, item)
viewer.current_changed.connect(update_details)   # (index), -1 when there are no items
viewer.status_changed.connect(...)               # (status)
viewer.zoom_changed.connect(...)                 # (zoom)
viewer.close_requested.connect(dialog.close)     # Esc or Space
```

- `items` is any sequence of `ViewerItem`; it is indexed as needed and never copied, so it may be lazy.
- `decoder(source, side, cancel) -> QImage | None` is the same callable `VirtualGrid` takes, run on a worker thread.
  `side` is 0 for the full picture and a pixel limit for the preview.
- `zoom` is screen pixels per picture pixel: 1.0 is one to one on the display, at any Windows scaling.
- `loop=True` makes next on the last item go to the first.
- `window_keys=True` makes the keys below work anywhere in the window, not only inside the viewer: for a viewer that
  fills a dialog with the app's own panel beside it. Text fields keep their keys.
- `add_widget(widget)` puts a widget of the app's own, such as a text button, in the top row beside the actions.
- `set_custom_view(widget)` shows the app's own view, such as a 3D model, where the picture is; None shows the picture
  again, and so does going to another item. Zoom controls are disabled meanwhile. The viewer parents the widget and never
  deletes it. `custom_view()` returns it.

## Behaviour

- A new item opens fitted. Fit shows the whole picture and never enlarges a small one. A fitted picture stays fitted
  when the widget is resized.
- Zooming keeps the point under the cursor still (buttons and keys: the centre). Zoom is limited to 16.0 above and to
  2% or the fitted size, whichever is smaller, below.
- A picture larger than the canvas can be dragged, but not beyond its edges. A smaller one is centred.
- When the full picture replaces its preview, a zoom or pan the user has already made is kept: the same part stays on
  screen at the same size.
- 1:1 is available once the full picture is there; a preview's pixels are not the picture's.
- Loading: the preview and the full picture start together. Once the current picture is done, the next and previous
  are decoded. Requests for items the user has stepped past are dropped or cancelled. Decoded pictures are kept up to
  `cache_mb`, the current one always.
- Workers touch no widget. Smaller copies for fast zoomed-out painting are made on the worker too.

## Keyboard

Left / Right: previous and next. `+` / `-`: zoom. `0` or `F`: fit. `1`: 1:1. Esc: `close_requested`; Space too, when the
canvas has focus (on a button it presses the button). These work while focus is anywhere in the viewer and not outside
it. Mouse: wheel zooms, drag pans, double-click switches between fit and 1:1.

## Screen reader

Every button has a name. The canvas is named with the item's title, and its description is the bottom row's text.

## Tokens

Kind `image_viewer`: canvas fill, border and message colour from semantic roles; radius, border and gap from tokens.
Buttons and text are library components and keep their own tokens.

## Motion

None.

## Gallery page

"Image viewer": generated pictures of different shapes, one that loads slowly, one whose original is missing and one
that cannot be opened, with an app action.

## Tests

`tests/widget/test_image_viewer.py`.

## Not in this version

Rotation, animated GIF, tiled deep zoom (a picture Qt refuses to decode whole is shown as failed or as its preview),
a filmstrip, and side-by-side comparison (5.6).
