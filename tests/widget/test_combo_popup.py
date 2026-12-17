"""The themed ComboBox popup: placement, size, surface and dismissal."""
import pytest
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtWidgets import QApplication, QComboBox

from vgforma_ui import ComboBox, ThemeManager


@pytest.fixture(autouse=True)
def _drain_popup_events(qapp):
    """Closing a popup posts window-deactivate events. Deliver them here, not in the next test."""
    yield
    for widget in qapp.topLevelWidgets():
        if widget.isVisible():
            widget.close()
    qapp.processEvents()
    qapp.processEvents()


def _install(qapp, **fields):
    return ThemeManager.install(qapp, theme={"schema_version": 2, "id": "combos", "extends": "mist",
                                             "components": {"combo_box": fields}})


def _combo(qtbot, items=("Name", "Date", "Size"), position=(120, 100), width=220, combo=None):
    combo = combo or ComboBox("Sort by", items)
    qtbot.addWidget(combo)
    combo.resize(width, 36)
    combo.move(*position)
    combo.show()
    qtbot.wait(20)
    return combo


def _open(combo, qtbot):
    combo.showPopup()
    qtbot.waitUntil(combo.view().isVisible)
    container = combo.view().window()
    m = ThemeManager.instance().snapshot.control("combo_box").metric("shadow_size")
    return container, container.geometry().adjusted(m, m, -m, -m)


def _anchor(combo):
    return QRect(combo.mapToGlobal(QPoint(0, 0)), combo.size())


def test_opens_below_with_leading_edges_aligned(qapp, qtbot):
    _install(qapp)
    combo = _combo(qtbot)
    _, surface = _open(combo, qtbot)
    gap = ThemeManager.instance().snapshot.control("combo_box").metric("anchor_gap")
    anchor = _anchor(combo)
    assert surface.topLeft() == QPoint(anchor.x(), anchor.y() + anchor.height() + gap)
    assert surface.width() >= combo.width()


def test_opens_above_when_there_is_no_room_below(qapp, qtbot):
    _install(qapp)
    work = QApplication.primaryScreen().availableGeometry()
    combo = _combo(qtbot, position=(120, work.bottom() - 60))
    _, surface = _open(combo, qtbot)
    assert surface.bottom() < _anchor(combo).top()
    assert work.contains(surface)


def test_right_to_left_aligns_right_edges(qapp, qtbot):
    _install(qapp)
    combo = ComboBox("Sort by", ["Longer than the control"])
    combo.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    _combo(qtbot, combo=combo, position=(500, 100), width=140)
    _, surface = _open(combo, qtbot)
    assert surface.right() == _anchor(combo).right()
    assert surface.width() > combo.width()


def test_long_lists_stop_at_the_row_limit(qapp, qtbot):
    _install(qapp, option_height=30, popup_padding=4)
    combo = ComboBox("Folder", [f"Folder {n}" for n in range(200)])
    combo.setMaxVisibleItems(6)
    _combo(qtbot, combo=combo)
    _, surface = _open(combo, qtbot)
    assert 6 * 30 <= surface.height() < 9 * 40
    assert combo.view().verticalScrollBar().maximum() > 0


def test_reopening_does_not_grow_the_popup(qapp, qtbot):
    _install(qapp)
    combo = _combo(qtbot)
    _, first = _open(combo, qtbot)
    for _ in range(3):
        combo.hidePopup()
        qtbot.wait(20)
        _, again = _open(combo, qtbot)
        assert again == first


def test_container_is_translucent_and_painted_from_tokens(qapp, qtbot):
    _install(qapp, popup_background="#D01234", border_width=0, shadow_size=20, popup_padding=10)
    combo = _combo(qtbot)
    container, _ = _open(combo, qtbot)
    assert container.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    image = container.grab().toImage()
    ratio = image.devicePixelRatio()
    colour = image.pixelColor(int(container.width() / 2 * ratio), int(25 * ratio))
    assert colour.name().upper() == "#D01234"


def test_click_in_the_shadow_closes_without_choosing(qapp, qtbot):
    _install(qapp, shadow_size=20)
    combo = _combo(qtbot)
    container, _ = _open(combo, qtbot)
    chosen = []
    combo.activated.connect(chosen.append)
    qtbot.mouseClick(container, Qt.MouseButton.LeftButton, pos=QPoint(5, 5))
    qtbot.waitUntil(lambda: not combo.view().isVisible())
    assert chosen == [] and combo.currentIndex() == 0


def test_editable_combo_uses_the_same_surface(qapp, qtbot):
    _install(qapp)
    combo = ComboBox("Tag", ["Rings", "Chains"])
    combo.setEditable(True)
    _combo(qtbot, combo=combo)
    container, _ = _open(combo, qtbot)
    assert container.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)


def test_host_combo_boxes_are_untouched(qapp, qtbot):
    _install(qapp)
    plain = QComboBox()
    plain.addItems(["One", "Two"])
    qtbot.addWidget(plain)
    plain.show()
    plain.showPopup()
    qtbot.wait(20)
    assert not plain.view().window().testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)


@pytest.mark.parametrize("mode,alpha", (("light", 0x24), ("dark", 0x50)))
def test_shadow_matches_menus(qapp, mode, alpha):
    theme = ThemeManager.install(qapp, mode=mode).snapshot
    assert theme.control("combo_box").color("shadow") == theme.control("menu").color("shadow") == f"#000000{alpha:02x}"
