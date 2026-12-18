"""SegmentedControl: keys, user versus programmatic selection, and painted states."""
import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QApplication, QStackedWidget, QWidget

from vgforma_ui import SegmentedControl, ThemeManager


def _install(qapp, **fields):
    return ThemeManager.install(qapp, theme={"schema_version": 2, "id": "segments", "extends": "mist",
                                             "components": {"segmented_control": fields}})


def _control(qtbot, variant="pill", size="md"):
    control = SegmentedControl("Settings section", variant=variant, size=size)
    control.add_item("general", "General")
    control.add_item("search", "Search")
    control.add_item("licence", "Licence", enabled=False)
    control.add_item("about", "About")
    qtbot.addWidget(control)
    control.resize(control.sizeHint())
    control.show()
    qtbot.wait(20)
    return control


def _signals(control):
    changed, activated = [], []
    control.selection_changed.connect(changed.append)
    control.item_activated.connect(activated.append)
    return changed, activated


def test_first_item_is_selected_and_reported(qapp, qtbot):
    _install(qapp)
    control = SegmentedControl("View")
    qtbot.addWidget(control)
    changed, activated = _signals(control)
    assert control.current_key() is None
    control.add_item("grid", "Grid")
    control.add_item("list", "List")
    assert control.current_key() == "grid" and changed == ["grid"] and activated == []


def test_setting_a_key_is_not_a_user_action(qapp, qtbot):
    _install(qapp)
    control = _control(qtbot)
    changed, activated = _signals(control)
    control.set_current_key("about")
    control.set_current_key("about")
    assert changed == ["about"] and activated == []
    with pytest.raises(KeyError):
        control.set_current_key("missing")


def test_click_selects_and_reports_once(qapp, qtbot):
    _install(qapp)
    control = _control(qtbot)
    changed, activated = _signals(control)
    qtbot.mouseClick(control, Qt.MouseButton.LeftButton, pos=control.tabRect(1).center())
    assert changed == activated == ["search"]
    qtbot.mouseClick(control, Qt.MouseButton.LeftButton, pos=control.tabRect(1).center())
    assert changed == activated == ["search"]


def test_item_text_updates_layout_and_tooltip_without_changing_selection(qapp, qtbot):
    _install(qapp)
    control = _control(qtbot)
    changed, activated = _signals(control)
    control.set_current_key("search")
    original = control.tabSizeHint(1)
    control.set_item_text("search", "Search (10,000 matches)")
    control.resize(control.sizeHint())
    qtbot.waitUntil(lambda: control.tabRect(1).width() > original.width())
    assert control.tabRect(1).height() == original.height()
    assert control.item_text("search") == control.tabToolTip(1) == "Search (10,000 matches)"
    assert control.current_key() == "search"
    assert changed == ["search"] and not activated


def test_visibility_preserves_keys_and_skips_hidden_items(qapp, qtbot):
    _install(qapp)
    control = _control(qtbot)
    changed, activated = _signals(control)
    control.set_item_visible("search", False)
    assert not control.is_item_visible("search")
    assert control.count() == 4 and control.current_key() == "general"
    qtbot.keyClick(control, Qt.Key.Key_Right)
    assert control.current_key() == "about"
    control.set_item_visible("about", False)
    assert control.current_key() == "general" and activated == ["about"]
    control.set_item_visible("search", True)
    assert control.item_text("search") == "Search"
    with pytest.raises(ValueError, match="hidden"):
        control.set_current_key("about")
    assert changed == ["about", "general"]


def test_equal_widths_ignore_hidden_items(qapp, qtbot):
    _install(qapp)
    control = _control(qtbot)
    control.set_equal_widths(True)
    control.set_item_text("search", "The item with the longest label")
    widest = control.tabSizeHint(0).width()
    control.set_item_visible("search", False)
    assert control.tabSizeHint(0).width() < widest
    control.set_item_visible("search", True)
    assert control.tabSizeHint(0).width() == widest


def test_all_hidden_and_restore_are_safe(qapp, qtbot):
    _install(qapp)
    control = _control(qtbot)
    for key in ("general", "search", "licence", "about"):
        control.set_item_visible(key, False)
    assert control.current_key() is None
    changed, activated = _signals(control)
    control.set_item_visible("search", True)
    assert control.current_key() == "search" and changed == ["search"] and not activated
    assert not control.grab().isNull()
    with pytest.raises(KeyError):
        control.set_item_text("missing", "Label")
    with pytest.raises(ValueError, match="empty"):
        control.set_item_text("search", "")


def test_disabled_item_cannot_be_clicked(qapp, qtbot):
    _install(qapp)
    control = _control(qtbot)
    qtbot.mouseClick(control, Qt.MouseButton.LeftButton, pos=control.tabRect(2).center())
    assert control.current_key() == "general"


def test_arrows_skip_disabled_items(qapp, qtbot):
    _install(qapp)
    control = _control(qtbot)
    control.set_current_key("search")
    _, activated = _signals(control)
    qtbot.keyClick(control, Qt.Key.Key_Right)
    qtbot.keyClick(control, Qt.Key.Key_Left)
    assert activated == ["about", "search"]


def test_home_and_end_go_to_enabled_ends(qapp, qtbot):
    _install(qapp)
    control = _control(qtbot)
    control.setTabEnabled(3, False)
    qtbot.keyClick(control, Qt.Key.Key_End)
    assert control.current_key() == "search"
    qtbot.keyClick(control, Qt.Key.Key_Home)
    assert control.current_key() == "general"


def test_wheel_leaves_the_selection_alone(qapp, qtbot):
    _install(qapp)
    control = _control(qtbot)
    point = QPointF(control.tabRect(0).center())
    for delta in (-120, 120):
        event = QWheelEvent(point, point, QPoint(), QPoint(0, delta), Qt.MouseButton.NoButton,
                            Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False)
        QApplication.sendEvent(control, event)
    assert control.current_key() == "general"


@pytest.mark.parametrize("key,text,icon", (("", "Empty key", None), ("general", "Repeated", None),
                                           ("new", " ", None), ("new", "New", "no-such-icon")))
def test_invalid_items_add_nothing(qapp, qtbot, key, text, icon):
    _install(qapp)
    control = _control(qtbot)
    with pytest.raises(ValueError):
        control.add_item(key, text, icon=icon)
    assert control.count() == 4


@pytest.mark.parametrize("kwargs", ({"variant": "chips"}, {"size": "xl"}))
def test_invalid_options_raise(qapp, kwargs):
    _install(qapp)
    with pytest.raises(ValueError):
        SegmentedControl("View", **kwargs)


def test_label_is_required(qapp):
    _install(qapp)
    with pytest.raises(ValueError):
        SegmentedControl("  ")


def test_accessible_name(qapp, qtbot):
    _install(qapp)
    assert _control(qtbot).accessibleName() == "Settings section"


def test_selection_does_not_move_items(qapp, qtbot):
    _install(qapp)
    control = _control(qtbot)
    before = [control.tabRect(i) for i in range(control.count())]
    control.set_current_key("about")
    qtbot.wait(20)
    assert [control.tabRect(i) for i in range(control.count())] == before


@pytest.mark.parametrize("size,height", (("sm", 26), ("md", 38), ("lg", 50)))
def test_heights_come_from_tokens(qapp, qtbot, size, height):
    _install(qapp, height_sm=26, height_md=38, height_lg=50)
    assert _control(qtbot, size=size).tabRect(0).height() == height


def test_size_and_theme_changes_relayout(qapp, qtbot):
    manager = _install(qapp, height_sm=26, height_lg=50)
    control = _control(qtbot, size="sm")
    control.set_control_size("lg")
    assert control.tabRect(0).height() == 50
    manager.load_theme({"schema_version": 2, "id": "taller", "extends": "mist",
                        "components": {"segmented_control": {"height_lg": 58}}})
    assert control.tabRect(0).height() == 58


def test_narrow_control_shrinks_items_and_keeps_full_text(qapp, qtbot):
    _install(qapp)
    control = _control(qtbot)
    natural = control.tabRect(0).width()
    control.resize(control.width() // 2, control.height())
    qtbot.waitUntil(lambda: control.tabRect(0).width() < natural)
    assert control.tabToolTip(0) == "General"


def test_removing_the_selected_item_reports_the_new_key(qapp, qtbot):
    _install(qapp)
    control = _control(qtbot)
    changed, activated = _signals(control)
    control.removeTab(0)
    assert changed == ["search"] and activated == []


def test_drives_a_stacked_widget(qapp, qtbot):
    _install(qapp)
    control = _control(qtbot)
    stack = QStackedWidget()
    qtbot.addWidget(stack)
    for _ in range(4):
        stack.addWidget(QWidget())
    control.currentChanged.connect(stack.setCurrentIndex)
    control.set_current_key("about")
    assert stack.currentIndex() == 3


def test_right_to_left_mirrors_items(qapp, qtbot):
    _install(qapp)
    control = _control(qtbot)
    control.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    qtbot.waitUntil(lambda: control.tabRect(0).x() > control.tabRect(3).x())


def test_pill_indicator_is_painted_from_tokens(qapp, qtbot):
    _install(qapp, indicator="#D01234", track="#1234D0")
    control = _control(qtbot)
    image = control.grab().toImage()
    ratio = image.devicePixelRatio()

    def at(rect):
        return image.pixelColor(int((rect.x() + 9) * ratio), int(rect.center().y() * ratio)).name().upper()

    assert at(control.tabRect(0)) == "#D01234"
    assert at(control.tabRect(1)) == "#1234D0"


def test_underline_is_painted_under_the_selected_item(qapp, qtbot):
    _install(qapp, underline="#D01234", indicator_thickness=4, focus_width=0)
    control = _control(qtbot, variant="underline")
    image = control.grab().toImage()
    ratio = image.devicePixelRatio()

    def at(rect):
        return image.pixelColor(int(rect.center().x() * ratio), int((rect.bottom() - 1) * ratio)).name().upper()

    assert at(control.tabRect(0)) == "#D01234"
    assert at(control.tabRect(1)) != "#D01234"


def test_indicator_slides_and_settles(qapp, qtbot):
    _install(qapp)
    control = _control(qtbot)
    control.set_current_key("about")
    assert control._animation.state() == control._animation.State.Running
    qtbot.waitUntil(lambda: control._progress == 1.0, timeout=2000)


def test_reduced_motion_is_instant(qapp, qtbot):
    manager = _install(qapp)
    manager.set_reduced_motion(True)
    control = _control(qtbot)
    control.set_current_key("about")
    assert control._progress == 1.0
    assert control._animation.state() == control._animation.State.Stopped
