# VirtualList item templates

Issue: 5.3 · Status: built · Spec written at commit: 6abd5a9

## Purpose

Show richer results in a narrow list or alongside a VirtualGrid. Rows remain painted
by a delegate. Use VirtualGrid when images are the primary content.

## API

```python
DetailedListItem(id, title, subtitle="", *, detail="", icon="", thumbnail=None, badges=())
ItemBadge(text, tone="neutral")
VirtualList(provider, item_template="detailed", thumbnail_cache_mb=32, thumbnail_decoder=decode_image)
```

Use the same synchronous or asynchronous providers. Their results are plain data
and the original item object is still returned on selection and activation. The
default template and ListItem remain compatible with current applications.
Apps can still use Qt's setItemDelegate and proxy models.

## Detailed row

- Fixed height per list, with a title, subtitle and optional detail line, and a
  leading named icon or thumbnail. Use the icon while the thumbnail is unavailable.
  Images preserve aspect ratio. Text elides. Badges are short passive labels on the
  trailing side and yield room to the title on narrow rows.
- Selection, hover and focus use the existing row treatment. Geometry is mirrored
  for RTL. Qt owns focus, key handling and selection. Full title and details are in
  the model's accessible and tooltip roles even if the row elides their display.
- Thumbnail identifiers are hashable and stable, as in VirtualGrid. Decode only
  visible rows on background workers, cancel offscreen work and share the existing
  byte-bounded cache implementation. Thumbnail completion does not alter row height.

## Gallery and verification

The Virtual list and Detailed list pages demonstrate both templates on the same 100,000-item synthetic
catalog. Check stable row sizes, paging and proxy identity, keyboard activation, RTL,
thumbnail scheduling and cache budget, and native light and dark renders.
