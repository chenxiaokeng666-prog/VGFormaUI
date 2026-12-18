"""VirtualGrid: layout, thumbnail loading and interaction (5.2)."""
import threading
import time

import pytest
import shiboken6
from PySide6.QtCore import QEvent, QPoint, QSortFilterProxyModel, Qt
from PySide6.QtGui import QContextMenuEvent, QHelpEvent, QImage
from PySide6.QtWidgets import QApplication, QToolTip

from vgforma_ui import (
    CancelToken,
    GridItem,
    ListItem,
    PageResult,
    SequenceProvider,
    ThemeManager,
    TileBadge,
    VirtualGrid,
    decode_image,
)


def image(side=64):
    result = QImage(side, side, QImage.Format.Format_ARGB32)
    result.fill(Qt.GlobalColor.red)
    return result


class Decoder:
    """Records requests. With ``gated``, decodes wait until ``release()`` or their token is cancelled."""

    def __init__(self, *, gated=False, result=image, error=None):
        self.gate = threading.Event()
        if not gated:
            self.gate.set()
        self.started = []
        self.tokens = {}
        self.threads = []
        self.result, self.error = result, error
        self._lock = threading.Lock()

    def release(self):
        self.gate.set()

    def __call__(self, source, side, cancel):
        with self._lock:
            self.tokens[source] = cancel
            self.threads.append(threading.current_thread())
            self.started.append(source)
        deadline = time.monotonic() + 10
        while not self.gate.wait(0.005):
            if cancel.cancelled or time.monotonic() > deadline:
                return None
        if self.error:
            raise self.error
        return self.result()


def items(count):
    return [GridItem(i, f"Design {i}", f"Rings {i}", source=i) for i in range(count)]


@pytest.fixture
def show(qapp, qtbot):
    ThemeManager.install(qapp, preset="mist", mode="light").set_reduced_motion(True)
    decoders, grids = [], []  # qtbot holds widgets weakly

    def build(count=600, decoder=None, width=900, height=600, provider=None, **options):
        decoder = decoder or Decoder()
        decoders.append(decoder)
        options.setdefault("page_size", 5000)
        grid = VirtualGrid(provider or SequenceProvider(items(count)), decoder=decoder, **options)
        qtbot.addWidget(grid)
        grids.append(grid)
        grid.resize(width, height)
        grid.show()
        grid.activateWindow()
        if count:
            qtbot.waitUntil(lambda: grid.list_model().loaded_count() == count)
        for _ in range(3):
            QApplication.processEvents()
        return grid, decoder

    yield build
    for decoder in decoders:
        decoder.release()


def rect_of(grid, row):
    return grid.visualRect(grid.list_model().index(row))


def scroll_far(grid, qtbot):
    bar = grid.verticalScrollBar()
    qtbot.waitUntil(lambda: bar.maximum() > 20000)
    bar.setValue(20000)


# ---- layout ----

def test_columns_share_the_width(show):
    grid, _ = show(tile_width=200)
    first_row = [row for row in range(20) if rect_of(grid, row).top() == rect_of(grid, 0).top()]
    assert len(first_row) == 4 and rect_of(grid, 0).width() >= 200


def test_wider_window_more_columns(show, qtbot):
    grid, _ = show(width=500, tile_width=200)
    grid.resize(1300, 600)
    qtbot.waitUntil(lambda: rect_of(grid, 5).top() == rect_of(grid, 0).top())


def test_tile_width_can_change(show, qtbot):
    grid, _ = show(tile_width=200)
    grid.set_tile_width(120)
    assert grid.tile_width() == 120
    qtbot.waitUntil(lambda: rect_of(grid, 5).top() == rect_of(grid, 0).top())


def test_all_tiles_are_the_same_size(show):
    grid, _ = show()
    assert len({rect_of(grid, row).size().toTuple() for row in range(8)}) == 1


@pytest.mark.parametrize("options", [{"tile_width": 0}, {"aspect": 0}, {"cache_mb": 0}])
def test_bad_options(qapp, options):
    with pytest.raises(ValueError):
        VirtualGrid(**options)


@pytest.mark.parametrize("options", [{"tone": "loud"}, {"corner": "middle"}, {"text": " "}])
def test_bad_badges(options):
    with pytest.raises(ValueError):
        TileBadge(**{"text": "New", **options})


# ---- what gets decoded ----

def test_decodes_off_the_gui_thread(show, qtbot):
    _grid, decoder = show()
    qtbot.waitUntil(lambda: bool(decoder.started))
    assert threading.main_thread() not in decoder.threads


def test_tiles_on_screen_come_first(show, qtbot):
    _grid, decoder = show()
    qtbot.waitUntil(lambda: len(decoder.started) >= 8)
    assert set(decoder.started[:6]) <= set(range(12))


def test_only_a_small_part_of_a_large_grid_is_decoded(show, qtbot):
    grid, decoder = show(count=5000)
    qtbot.waitUntil(lambda: grid._thumbs.idle() and bool(decoder.started))
    qtbot.wait(100)
    assert len(decoder.started) < 100


def test_scrolling_away_cancels_running_decodes(show, qtbot):
    grid, decoder = show(count=3000, decoder=Decoder(gated=True))
    qtbot.waitUntil(lambda: bool(decoder.started))
    token = decoder.tokens[decoder.started[0]]
    scroll_far(grid, qtbot)
    qtbot.waitUntil(lambda: token.cancelled)


def test_queued_decodes_for_tiles_scrolled_past_never_start(show, qtbot):
    grid, decoder = show(count=3000, decoder=Decoder(gated=True))
    qtbot.waitUntil(lambda: len(decoder.started) == 3)  # one per worker, all blocked; the rest are queued
    before = set(decoder.started)
    scroll_far(grid, qtbot)
    qtbot.waitUntil(lambda: any(source > 200 for source in decoder.started))
    decoder.release()
    qtbot.waitUntil(grid._thumbs.idle)
    assert {s for s in decoder.started if s < 40} == before


def test_a_cancelled_tile_is_decoded_when_it_comes_back(show, qtbot):
    grid, decoder = show(count=3000, decoder=Decoder(gated=True))
    qtbot.waitUntil(lambda: 0 in decoder.started)
    scroll_far(grid, qtbot)
    qtbot.waitUntil(lambda: decoder.tokens[0].cancelled)
    decoder.release()
    grid.verticalScrollBar().setValue(0)
    qtbot.waitUntil(lambda: grid._thumbs.has(0))


def test_nothing_is_requested_while_hidden(qapp, qtbot):
    ThemeManager.install(qapp)
    decoder = Decoder()
    grid = VirtualGrid(SequenceProvider(items(100)), decoder=decoder)
    qtbot.addWidget(grid)
    grid.list_model().fetchMore()
    qtbot.wait(150)
    assert not decoder.started


def test_hiding_cancels(show, qtbot):
    grid, decoder = show(decoder=Decoder(gated=True))
    qtbot.waitUntil(lambda: bool(decoder.started))
    token = decoder.tokens[decoder.started[0]]
    grid.hide()
    qtbot.waitUntil(lambda: token.cancelled)


def test_an_item_without_a_source_is_not_decoded(show, qtbot):
    _grid, decoder = show(count=1, provider=SequenceProvider([ListItem(1, "No picture")]))
    qtbot.wait(150)
    assert not decoder.started


# ---- failures and the cache ----

@pytest.mark.parametrize("kwargs", [{"result": lambda: None}, {"error": OSError("corrupt")}], ids=["none", "raises"])
def test_unavailable_is_remembered_until_reload(show, qtbot, kwargs):
    grid, decoder = show(count=2, decoder=Decoder(**kwargs))
    qtbot.waitUntil(lambda: grid._thumbs.failed(0) and grid._thumbs.failed(1))
    grid.viewport().update()
    qtbot.wait(150)
    assert sorted(decoder.started) == [0, 1]
    grid.reload_thumbnails()
    qtbot.waitUntil(lambda: len(decoder.started) == 4)


def test_cache_stays_under_its_limit_while_scrolling(show, qtbot):
    grid, _decoder = show(count=3000, cache_mb=8, decoder=Decoder(result=lambda: image(256)), width=500, height=400)
    bar = grid.verticalScrollBar()
    qtbot.waitUntil(lambda: bar.maximum() > 40000)
    for step in range(12):
        bar.setValue(step * 3000)
        qtbot.wait(40)
        qtbot.waitUntil(grid._thumbs.idle)
        assert grid._thumbs.cached_bytes() <= 8 * 1024 * 1024


def test_a_cache_too_small_for_the_screen_does_not_loop(show, qtbot):
    grid, decoder = show(count=60, cache_mb=1, decoder=Decoder(result=lambda: image(400)))
    qtbot.waitUntil(lambda: grid._thumbs.idle() and bool(decoder.started))
    qtbot.wait(150)
    settled = len(decoder.started)
    qtbot.wait(300)
    assert len(decoder.started) == settled


def test_destroying_the_grid_stops_its_workers(qapp, qtbot):
    ThemeManager.install(qapp)
    decoder = Decoder(gated=True)
    grid = VirtualGrid(SequenceProvider(items(60)), decoder=decoder)  # not given to qtbot: the test deletes it
    grid.resize(900, 600)
    grid.show()
    qtbot.waitUntil(lambda: bool(decoder.started))
    workers = list(dict.fromkeys(decoder.threads))
    token = decoder.tokens[decoder.started[0]]
    shiboken6.delete(grid)
    assert token.cancelled
    qtbot.waitUntil(lambda: not any(worker.is_alive() for worker in workers))


# ---- the default decoder ----

def test_decode_image_scales_down(tmp_path):
    path = tmp_path / "ring.png"
    big = QImage(1200, 600, QImage.Format.Format_RGB32)
    big.fill(Qt.GlobalColor.blue)
    assert big.save(str(path))
    result = decode_image(str(path), 256, CancelToken())
    assert (result.width(), result.height()) == (256, 128)


def test_decode_image_does_not_scale_up(tmp_path):
    path = tmp_path / "small.png"
    assert image(40).save(str(path))
    assert decode_image(path, 256, CancelToken()).width() == 40


@pytest.mark.parametrize("name", ["missing.png", "broken.png"])
def test_decode_image_returns_none(tmp_path, name):
    if name == "broken.png":
        (tmp_path / name).write_bytes(b"not a picture")
    assert decode_image(tmp_path / name, 256, CancelToken()) is None


def test_decode_image_honours_cancellation(tmp_path):
    path = tmp_path / "ring.png"
    assert image().save(str(path))
    token = CancelToken()
    token.cancel()
    assert decode_image(path, 256, token) is None


# ---- keyboard and mouse ----

def test_arrows_move_by_tile_and_by_row(show, qtbot):
    grid, _ = show(tile_width=200)
    grid.setFocus()
    grid.setCurrentIndex(grid.list_model().index(0))
    qtbot.keyClick(grid, Qt.Key.Key_Right)
    assert grid.current_item().id == 1
    qtbot.keyClick(grid, Qt.Key.Key_Down)
    assert grid.current_item().id == 5


def test_enter_opens(show, qtbot):
    grid, _ = show()
    opened = []
    grid.item_activated.connect(opened.append)
    grid.setFocus()
    grid.setCurrentIndex(grid.list_model().index(2))
    qtbot.keyClick(grid, Qt.Key.Key_Return)
    assert [item.id for item in opened] == [2]


def test_space_previews(show, qtbot):
    grid, _ = show()
    seen = []
    grid.preview_requested.connect(seen.append)
    grid.setFocus()
    grid.setCurrentIndex(grid.list_model().index(3))
    qtbot.keyClick(grid, Qt.Key.Key_Space)
    assert [item.id for item in seen] == [3]


def _context(grid, reason, pos):
    event = QContextMenuEvent(reason, pos, grid.viewport().mapToGlobal(pos))
    QApplication.sendEvent(grid.viewport(), event)


def test_right_click_asks_for_a_menu_on_that_tile(show):
    grid, _ = show()
    seen = []
    grid.context_requested.connect(lambda item, _pos: seen.append(item.id))
    _context(grid, QContextMenuEvent.Reason.Mouse, rect_of(grid, 2).center())
    assert seen == [2] and grid.current_item().id == 2


def test_the_menu_key_asks_for_the_current_tile(show):
    grid, _ = show()
    seen = []
    grid.context_requested.connect(lambda item, _pos: seen.append(item.id))
    grid.setCurrentIndex(grid.list_model().index(1))
    _context(grid, QContextMenuEvent.Reason.Keyboard, QPoint())
    assert seen == [1]


def test_right_click_keeps_a_multiple_selection(show):
    grid, _ = show(multi_select=True)
    grid.selectAll()
    _context(grid, QContextMenuEvent.Reason.Mouse, rect_of(grid, 2).center())
    assert len(grid.selected_items()) == 600


def test_multi_select_with_ctrl(show, qtbot):
    grid, _ = show(multi_select=True)
    port = grid.viewport()
    qtbot.mouseClick(port, Qt.MouseButton.LeftButton, pos=rect_of(grid, 0).center())
    qtbot.mouseClick(port, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.ControlModifier, rect_of(grid, 2).center())
    assert [item.id for item in grid.selected_items()] == [0, 2]


# ---- hover actions ----

@pytest.fixture
def with_action(show):
    grid, _ = show()
    grid.add_hover_action("reveal", "Show in folder", icon="folder")
    ((key, button),) = grid._action_rects(rect_of(grid, 1))
    assert key == "reveal"
    seen = []
    grid.action_triggered.connect(lambda name, item: seen.append((name, item.id)))
    return grid, button, seen


def test_hover_action(with_action, qtbot):
    grid, button, seen = with_action
    qtbot.mouseClick(grid.viewport(), Qt.MouseButton.LeftButton, pos=button.center())
    assert seen == [("reveal", 1)]


def test_a_hover_action_does_not_change_the_selection(with_action, qtbot):
    grid, button, _seen = with_action
    qtbot.mouseClick(grid.viewport(), Qt.MouseButton.LeftButton, pos=button.center())
    assert grid.selected_items() == []


def test_releasing_elsewhere_cancels_a_hover_action(with_action, qtbot):
    grid, button, seen = with_action
    qtbot.mousePress(grid.viewport(), Qt.MouseButton.LeftButton, pos=button.center())
    qtbot.mouseRelease(grid.viewport(), Qt.MouseButton.LeftButton, pos=rect_of(grid, 3).center())
    assert not seen


@pytest.mark.parametrize(("key", "label", "icon"), [("", "Open", "folder"), ("a", " ", "folder"), ("a", "A", "nope")])
def test_bad_hover_actions(show, key, label, icon):
    grid, _ = show(count=1)
    with pytest.raises(ValueError):
        grid.add_hover_action(key, label, icon=icon)


def test_explicit_tile_tooltip_follows_the_displayed_index(show):
    rows = [GridItem(1, "Zulu", "Folder one", tooltip="Catalog/one.jpg"),
            GridItem(2, "Alpha", "Folder two")]
    grid, _ = show(count=2, provider=SequenceProvider(rows))
    model = grid.list_model()
    assert model.index(1).data(Qt.ItemDataRole.ToolTipRole) == "Alpha\nFolder two"
    proxy = QSortFilterProxyModel(grid)
    proxy.setSourceModel(model)
    proxy.sort(0)
    grid.setModel(proxy)
    assert proxy.index(1, 0).data(Qt.ItemDataRole.ToolTipRole) == "Catalog/one.jpg"
    pos = grid.visualRect(proxy.index(1, 0)).center()
    event = QHelpEvent(QEvent.Type.ToolTip, pos, grid.viewport().mapToGlobal(pos))
    QApplication.sendEvent(grid.viewport(), event)
    assert QToolTip.text() == "Catalog/one.jpg"
    QToolTip.hideText()


def test_filtered_proxy_loads_only_its_displayed_thumbnails(show, qtbot):
    from PySide6.QtCore import QRegularExpression

    rows = [GridItem(i, f"Design {i:03d}", source=i) for i in range(100)]
    grid, decoder = show(count=100, provider=SequenceProvider(rows), decoder=Decoder(gated=True))
    proxy = QSortFilterProxyModel(grid)
    proxy.setSourceModel(grid.list_model())
    proxy.setFilterRegularExpression(QRegularExpression("Design 099"))
    grid.setModel(proxy)
    grid.grab()
    qtbot.waitUntil(lambda: 99 in decoder.started)
    decoder.release()
    qtbot.waitUntil(lambda: grid._thumbs.has(99))
    assert grid._item_at(proxy.index(0, 0)).id == 99


def test_hover_action_tooltip_takes_precedence(show, monkeypatch, qtbot):
    grid, _ = show(count=1, provider=SequenceProvider([GridItem(1, "Design", tooltip="Catalog/one.jpg")]))
    grid.add_hover_action("reveal", "Show in folder", icon="folder")
    seen = []
    monkeypatch.setattr(QToolTip, "showText", lambda _pos, text, *_args: seen.append(text))
    qtbot.mouseMove(grid.viewport(), pos=rect_of(grid, 0).center())
    ((_, button),) = grid._action_rects(rect_of(grid, 0))
    pos = button.center()
    event = QHelpEvent(QEvent.Type.ToolTip, pos, grid.viewport().mapToGlobal(pos))
    QApplication.sendEvent(grid.viewport(), event)
    assert seen == ["Show in folder"]


# ---- drag out, accessibility, providers ----

def test_drag_data_is_the_selected_files(show, tmp_path):
    paths = [tmp_path / "a.jpg", tmp_path / "b.jpg"]
    for path in paths:
        path.write_bytes(b"x")
    rows = [GridItem(0, "a", file=str(paths[0])), GridItem(1, "b", file=str(paths[1])), GridItem(2, "no file")]
    grid, _ = show(count=3, provider=SequenceProvider(rows), multi_select=True)
    grid.selectAll()
    urls = grid._drag_data().urls()
    assert [url.toLocalFile().replace("\\", "/") for url in urls] == [str(p).replace("\\", "/") for p in paths]


def test_nothing_to_drag_without_files(show):
    grid, _ = show(multi_select=True)
    grid.selectAll()
    assert grid._drag_data() is None


def test_accessible_text(show):
    rows = [GridItem(0, "Halo ring", "Rings", badges=(TileBadge("Strong 92%"), TileBadge("3D", corner="start")))]
    grid, _ = show(count=1, provider=SequenceProvider(rows))
    index = grid.list_model().index(0)
    assert index.data(Qt.ItemDataRole.AccessibleTextRole) == "Halo ring"
    assert index.data(Qt.ItemDataRole.AccessibleDescriptionRole) == "Rings, Strong 92%, 3D"


def test_async_provider(show):
    class Slow:
        def fetch_page(self, offset, limit, cancel):
            cancel.wait(0.1)
            return PageResult(items(30)[offset:offset + limit], total=30)

    grid, _ = show(count=30, provider=Slow())
    assert grid.list_model().loaded_count() == 30


@pytest.mark.parametrize(("preset", "mode"), [("mist", "light"), ("mist", "dark"), ("high-contrast", "dark")])
def test_renders_every_state(show, qtbot, qapp, preset, mode):
    rows = [GridItem(0, "Ready", source=0, badges=(TileBadge("New", tone="success"),)),
            GridItem(1, "Also ready", "With a subtitle", source=1), ListItem(2, "No preview")]
    grid, _ = show(count=3, provider=SequenceProvider(rows), multi_select=True)
    manager = ThemeManager.install(qapp, preset=preset, mode=mode)
    grid.add_hover_action("reveal", "Show in folder", icon="folder")
    grid.selectAll()
    qtbot.wait(100)
    assert not grid.grab().isNull()
    manager.set_preset("mist")


# Qt decides how many columns fit, and at some widths it is one fewer than width // cell.
@pytest.mark.parametrize("extra", range(0, 16))
def test_the_tiles_on_screen_get_their_pictures_far_down_at_any_width(show, qtbot, extra):
    grid, _ = show(count=3000, width=812 + extra, height=500, tile_width=190)
    scroll_far(grid, qtbot)
    viewport = grid.viewport().rect()

    def on_screen_ready():
        model = grid.list_model()
        first = grid.indexAt(QPoint(20, 20)).row()
        rows = [row for row in range(max(0, first - 12), first + 40)
                if grid.visualRect(model.index(row)).intersects(viewport)]
        return bool(rows) and all(grid._thumbs.has(row) for row in rows)

    qtbot.waitUntil(on_screen_ready, timeout=2500)


def test_action_filter_hides_and_blocks_disallowed_actions(show, qtbot):
    rows = [GridItem(0, "With file", file="a.png"), GridItem(1, "No file")]
    grid, _ = show(count=2, provider=SequenceProvider(rows))
    grid.add_hover_action("reveal", "Show in folder", icon="folder")
    grid.add_hover_action("copy", "Copy", icon="copy")
    grid.set_action_filter(lambda key, item: bool(getattr(item, "file", "")) or key == "copy")

    seen = []
    grid.action_triggered.connect(lambda key, item: seen.append((key, item.id)))

    # Tile 0 gets both actions; tile 1 gets only "copy".
    assert [k for k, _ in grid._action_rects(rect_of(grid, 0), rows[0])] == ["reveal", "copy"]
    rects_one = grid._action_rects(rect_of(grid, 1), rows[1])
    assert [k for k, _ in rects_one] == ["copy"]

    qtbot.mouseClick(grid.viewport(), Qt.MouseButton.LeftButton, pos=rects_one[0][1].center())
    assert seen == [("copy", 1)]


def test_drag_filter_excludes_filtered_items(show, tmp_path):
    keep, drop = tmp_path / "keep.png", tmp_path / "drop.png"
    rows = [GridItem(0, "Keep", file=str(keep)), GridItem(1, "Drop", file=str(drop))]
    grid, _ = show(count=2, provider=SequenceProvider(rows), multi_select=True)
    grid.set_drag_filter(lambda item: item.id == 0)
    grid.selectAll()
    urls = grid._drag_data().urls()
    assert [url.toLocalFile().replace("\\", "/") for url in urls] == [str(keep).replace("\\", "/")]
