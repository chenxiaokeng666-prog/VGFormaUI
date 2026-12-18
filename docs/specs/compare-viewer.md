# CompareViewer

Issue: 5.6 · Status: built · Spec written at commit: 6abd5a9

## Purpose and API

Compare two designs or suspected duplicates side by side. Uses two existing ImageViewer
instances for asynchronous full pictures, previews, fit, and 1:1.

```python
viewer = CompareViewer(parent=None, linked=True, decoder=decode_image, cache_mb=256)
viewer.set_items(reference, candidate)  # ViewerItem or None per side
viewer.set_linked(False)
viewer.fit()
viewer.actual_size()
```

The Reference and Candidate panes have independent image titles and status. The shared controls
provide Link views, Fit and 1:1. The per-pane zoom controls remain available for local input.
Use first_view() and second_view() to read the underlying ImageViewer state or focus a pane.
linked_changed(bool) fires on effective changes and close_requested() can close a host dialog.

## View synchronization

Linked views use equal magnification and normalized image coordinates for the center. Individual
image bounds still clamp each pane independently. Linking starts when both originals are
available. Fit fits each image to its own pane. 1:1 uses actual physical-pixel magnification.
While unlinked, the shared Fit and 1:1 controls affect the
most recently focused or used pane. Relinking takes the active pane as the reference. A late
decode catches up to the linked ready pane without carrying view state into a new pair. The
configured cache budget is split between the panes; as in ImageViewer, each current image is held.

## Keyboard and accessibility

Tab reaches the link switch, shared controls and both viewers. With focus in a pane, + / - zoom,
0 / F fit, 1 selects actual size, and Ctrl+Arrow pans. Esc requests close. Pane names remain
distinct even when the images have the same title. No new animation.

## Verification

Use the gallery for light/dark and the standalone Catalog app pilot for real catalog images. Test
linked and unlinked zoom and pan, different image sizes, late decoding, keyboard input, pair
replacement, and receivers disappearing with work pending.
