import threading

import pytest
from PySide6.QtCore import QSortFilterProxyModel, Qt
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QWidget

from vgforma_ui import DetailedListItem, ItemBadge, ListItem, SequenceProvider, VirtualList


def test_details_are_available_to_qt_even_when_elided(qtbot):
    item = DetailedListItem(1, "Wedding band", "Gold", detail="Updated today", badges=(ItemBadge("Ready", "success"),))
    view = VirtualList(SequenceProvider([item]), item_template="detailed")
    qtbot.addWidget(view)
    view.resize(150, 160)
    view.show()
    model = view.list_model()
    qtbot.waitUntil(lambda: model.loaded_count() == 1)
    index = model.index(0)
    assert index.data(Qt.ItemDataRole.AccessibleTextRole) == "Wedding band"
    assert index.data(Qt.ItemDataRole.AccessibleDescriptionRole) == "Gold, Updated today, Ready"
    assert index.data(Qt.ItemDataRole.ToolTipRole) == "Wedding band\nGold\nUpdated today\nReady"
    assert not view.viewport().findChildren(QWidget)
    assert not view.grab().isNull()


def test_uniform_height_and_keyboard_activation_through_a_proxy(qtbot):
    plain = ListItem(1, "Zulu")
    detail = DetailedListItem(2, "Alpha", "Collection", detail="Updated", icon="folder")
    view = VirtualList(SequenceProvider([plain, detail]), item_template="detailed")
    qtbot.addWidget(view)
    view.list_model().fetchMore()
    proxy = QSortFilterProxyModel(view)
    proxy.setSourceModel(view.list_model())
    proxy.sort(0)
    view.setModel(proxy)
    view.show()
    view.setCurrentIndex(proxy.index(1, 0))
    activated = []
    view.item_activated.connect(activated.append)
    qtbot.keyClick(view, Qt.Key.Key_Up)
    qtbot.keyClick(view, Qt.Key.Key_Return)
    assert activated == [detail]
    assert view.current_item() is detail
    assert view.visualRect(proxy.index(0, 0)).height() == view.visualRect(proxy.index(1, 0)).height() > 0


def test_thumbnails_decode_visible_rows_on_workers_and_follow_scroll(qtbot):
    calls = []

    def decode(source, side, cancel):
        calls.append((source, threading.get_ident()))
        if cancel.cancelled:
            return None
        image = QImage(side * 2, side * 2, QImage.Format.Format_ARGB32)
        image.fill(QColor("red"))
        return image

    items = [DetailedListItem(i, str(i), thumbnail=i) for i in range(1000)]
    view = VirtualList(SequenceProvider(items), item_template="detailed", thumbnail_decoder=decode, page_size=80)
    qtbot.addWidget(view)
    view.resize(440, 210)
    view.show()
    qtbot.waitUntil(lambda: view._thumbnail(0) is not None)
    assert 0 < len(calls) < 20
    assert all(thread != threading.get_ident() for _, thread in calls)
    assert view._thumbnail(0).width() <= view._thumbnail_side()
    first_height = view.visualRect(view.model().index(0, 0)).height()
    view.scrollTo(view.model().index(40, 0))
    qtbot.waitUntil(lambda: view._thumbnail(40) is not None)
    assert view.visualRect(view.model().index(40, 0)).height() == first_height
    assert view._thumbnails.cached_bytes() <= view._thumbnails.limit
    assert view.list_model().loaded_count() < len(items)


def test_rtl_keeps_the_thumbnail_at_the_leading_edge(qtbot):
    def decode(_source, side, _cancel):
        image = QImage(side, side, QImage.Format.Format_ARGB32)
        image.fill(QColor("#F900DA"))
        return image

    item = DetailedListItem(1, "Design", thumbnail="image")
    view = VirtualList(SequenceProvider([item]), item_template="detailed", thumbnail_decoder=decode)
    qtbot.addWidget(view)
    view.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    view.resize(440, 180)
    view.show()
    qtbot.waitUntil(lambda: view._thumbnail("image") is not None)
    image = view.viewport().grab().toImage()
    for x in (image.width() // 10, image.width() * 9 // 10):
        found = any(image.pixelColor(x, y).name() == "#f900da" for y in range(image.height()))
        assert found == (x > image.width() // 2)


def test_invalid_template_and_badge_are_rejected(qapp):
    with pytest.raises(ValueError, match="item_template"):
        VirtualList(item_template="unknown")
    with pytest.raises(ValueError, match="tone"):
        ItemBadge("Status", "unknown")
