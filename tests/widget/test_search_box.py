"""SearchBox."""
import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QInputMethodEvent
from PySide6.QtWidgets import QApplication, QDialog, QWidget

from vgforma_ui import Menu, SearchBox, ThemeManager
from vgforma_ui.theme.manager import current_theme


@pytest.fixture
def manager(qapp):
    theme = ThemeManager.install(qapp, preset="mist", mode="light")
    theme.set_reduced_motion(True)
    return theme


@pytest.fixture
def host(manager, qtbot):
    widget = QWidget()
    qtbot.addWidget(widget)
    widget.resize(900, 300)
    widget.show()
    return widget


def make(host, width=600, **kwargs):
    box = SearchBox("Search photos", host, **kwargs)
    box.move(20, 20)
    box.resize(width, box.height())
    box.show()
    QApplication.processEvents()
    return box


@pytest.fixture
def box(host):
    return make(host, debounce_ms=40)


def record(signal):
    seen = []
    signal.connect(seen.append)
    return seen


# ---- construction ----

def test_label_names_the_field_and_is_the_default_placeholder(box):
    assert box.accessibleName() == "Search photos" and box.placeholderText() == "Search photos"


def test_placeholder(host):
    assert make(host, placeholder="Type a code").placeholderText() == "Type a code"


@pytest.mark.parametrize(("kwargs", "error"), [
    ({"size": "xl"}, ValueError), ({"debounce_ms": -1}, ValueError), ({"debounce_ms": 1.5}, TypeError),
])
def test_bad_options(manager, kwargs, error):
    with pytest.raises(error):
        SearchBox("Search", **kwargs)


def test_empty_label(manager):
    with pytest.raises(ValueError, match="accessible name"):
        SearchBox("  ")


# ---- query_changed ----

def test_typing_is_debounced_into_one_query(box, qtbot):
    seen = record(box.query_changed)
    qtbot.keyClicks(box, "ring")
    assert seen == [] and box.query() == ""
    qtbot.waitUntil(lambda: seen == ["ring"])
    assert box.query() == "ring"


def test_flush_settles_now(box):
    seen = record(box.query_changed)
    box.setText("ring")
    box.flush()
    assert seen == ["ring"]


def test_query_is_trimmed_and_not_repeated(box):
    seen = record(box.query_changed)
    for text in ("ring", "ring ", "  ring"):
        box.setText(text)
        box.flush()
    assert seen == ["ring"]


def test_clearing_is_immediate(box):
    box.setText("ring")
    box.flush()
    seen = record(box.query_changed)
    box.clear()
    assert seen == [""]


def test_clearing_cancels_a_pending_query(box, qtbot):
    seen = record(box.query_changed)
    box.setText("ring")
    box.clear()
    qtbot.wait(90)
    assert seen == []


def test_zero_debounce_is_immediate(host):
    box = make(host, debounce_ms=0)
    seen = record(box.query_changed)
    box.setText("a")
    assert seen == ["a"]


def test_text_being_composed_is_not_a_query(box, qtbot):
    seen = record(box.query_changed)
    QApplication.sendEvent(box, QInputMethodEvent("ri", []))
    qtbot.wait(90)
    assert seen == []
    commit = QInputMethodEvent()
    commit.setCommitString("ring")
    QApplication.sendEvent(box, commit)
    qtbot.waitUntil(lambda: seen == ["ring"])


# ---- search_requested ----

def test_enter_requests_a_search_with_the_settled_query(box, qtbot):
    order = []
    box.query_changed.connect(lambda q: order.append(("query", q)))
    box.search_requested.connect(lambda q: order.append(("search", q)))
    qtbot.keyClicks(box, "ring")
    qtbot.keyClick(box, Qt.Key.Key_Return)
    assert order == [("query", "ring"), ("search", "ring")]


def test_the_same_search_can_be_requested_again(box, qtbot):
    seen = record(box.search_requested)
    box.setText("ring")
    qtbot.keyClick(box, Qt.Key.Key_Return)
    qtbot.keyClick(box, Qt.Key.Key_Return)
    assert seen == ["ring", "ring"]


@pytest.mark.parametrize("text", ["", "   "])
def test_enter_with_nothing_to_search(box, qtbot, text):
    seen = record(box.search_requested)
    box.setText(text)
    qtbot.keyClick(box, Qt.Key.Key_Return)
    assert seen == []


def test_set_text_never_requests_a_search(box, qtbot):
    seen = record(box.search_requested)
    box.setText("ring")
    qtbot.wait(90)
    assert seen == []


def test_action_button_requests_a_search(host):
    box = make(host, action="Search")
    seen = record(box.search_requested)
    box.setText("ring")
    box._action.click()
    assert seen == ["ring"]


def test_action_text_can_change_and_be_removed(box):
    box.set_action_text("Find")
    assert box.action_text() == "Find"
    box.set_action_text("")
    assert box.action_text() == ""


# ---- clear button and Escape ----

def test_clear_button_shows_only_with_text(box):
    assert not box._clear.isVisible()
    box.setText("ring")
    assert box._clear.isVisible()
    box._clear.defaultAction().trigger()
    assert box.text() == "" and not box._clear.isVisible()


def test_no_clear_button_when_read_only_or_disabled(box):
    box.setText("ring")
    box.setReadOnly(True)
    assert not box._clear.isVisible()
    box.setReadOnly(False)
    box.setEnabled(False)
    assert not box._clear.isVisible()


def test_text_does_not_move_when_the_clear_button_appears(box):
    before = box.textMargins()
    box.setText("ring")
    QApplication.processEvents()
    assert box.textMargins() == before


def test_escape_clears_first_and_then_reaches_the_dialog(manager, qtbot):
    dialog = QDialog()
    qtbot.addWidget(dialog)
    box = SearchBox("Search", dialog)
    dialog.show()
    box.setFocus()
    box.setText("ring")
    qtbot.keyClick(box, Qt.Key.Key_Escape)
    assert box.text() == "" and dialog.isVisible()
    qtbot.keyClick(box, Qt.Key.Key_Escape)
    assert not dialog.isVisible()


# ---- chip and icon actions ----

def test_chip(box):
    clicks = []
    box.chip_clicked.connect(lambda: clicks.append(1))
    box.set_chip("Smart")
    assert box.chip_text() == "Smart"
    box._chip.click()
    assert clicks == [1]
    box.set_chip("")
    assert box.chip_text() == ""


def test_chip_opens_its_menu(box, qtbot):
    menu = Menu(parent=box)
    menu.add_item("Smart")
    box.set_chip("Smart", menu)
    box._chip.click()
    qtbot.waitUntil(menu.isVisible)
    menu.close()


def test_icon_action(box):
    button = box.add_icon_action("camera", "Search by photo")
    assert button.accessibleName() == "Search by photo" and button.parent() is box


def test_unknown_icon(box):
    with pytest.raises(ValueError, match="Unknown icon"):
        box.add_icon_action("nope", "Nope")


# ---- layout ----

def full(host, width=700):
    box = make(host, width=width, size="lg", action="Search")
    box.set_chip("Smart")
    box.add_icon_action("camera", "Search by photo")
    QApplication.processEvents()
    return box


def test_parts_sit_inside_the_field_in_order_without_overlapping(host):
    box = full(host)
    box.setText("ring")
    parts = [box._clear, box._chip, box._icon_actions[0], box._action]
    rects = [p.geometry() for p in parts]
    assert all(box.rect().contains(r) for r in rects)
    assert all(a.right() < b.left() for a, b in zip(rects, rects[1:], strict=False))


def test_the_text_stays_clear_of_the_parts(host):
    box = full(host)
    assert box.width() - box.textMargins().right() <= box._chip.x()


def test_right_to_left_mirrors_the_parts(host):
    box = full(host)
    box.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    QApplication.processEvents()
    assert box._action.x() < box._icon_actions[0].x() < box._chip.x() < box._clear.x()
    assert box.textMargins().left() > box.textMargins().right()


def test_minimum_width_grows_with_the_parts(host):
    box = make(host)
    before = box.minimumSizeHint().width()
    box.set_action_text("Search")
    assert box.minimumSizeHint().width() > before


@pytest.mark.parametrize("size", ["sm", "md", "lg"])
def test_height_follows_size(host, size):
    box = make(host, size=size)
    assert box.height() == current_theme().control("search_box").metric(f"height_{size}")


def test_size_can_change(box):
    box.set_control_size("lg")
    assert box.control_size() == "lg"
    assert box.height() == current_theme().control("search_box").metric("height_lg")


def test_focus_does_not_change_the_size(box, qtbot):
    before = box.size()
    box.setFocus()
    qtbot.wait(20)
    assert box.size() == before


# ---- styling ----

def test_style(host):
    box = make(host, style={"background": "#d01234"})
    box.ensurePolished()
    assert host.grab().toImage().pixelColor(box.x() + 300, box.y() + 6).name() == "#d01234"
    box.set_style_overrides(None)
    assert box.styleSheet() == ""


def test_parts_follow_the_curve_of_the_field(host):
    box = full(host)
    for part in (box._chip, box._icon_actions[0], box._action):
        assert f'border-radius: {part.height() // 2}px' in part.styleSheet()


def test_icon_action_uses_themed_tooltip(host):
    from PySide6.QtCore import QEvent, QPoint
    from PySide6.QtGui import QHelpEvent

    from vgforma_ui.components.tooltip import Tooltip

    box = full(host)
    camera = box._icon_actions[0]
    assert any(isinstance(child, Tooltip) for child in camera.children())
    event = QHelpEvent(QEvent.Type.ToolTip, QPoint(2, 2), camera.mapToGlobal(QPoint(2, 2)))
    assert QApplication.sendEvent(camera, event)


def test_chip_menu_paints_chevron_icon(host):
    box = make(host, width=700, size="lg", action="Search")
    menu = Menu(host)
    menu.addAction("Smart")
    box.set_chip("Smart", menu=menu)
    QApplication.processEvents()
    chip = box._chip
    assert chip is not None and not chip.icon().isNull()
    img = chip.grab().toImage()
    bg = img.pixelColor(chip.width() // 2, 4)
    chevron_pixels = sum(
        1
        for x in range(chip.width() * 2 // 3, chip.width() - 6)
        for y in range(6, chip.height() - 6)
        if img.pixelColor(x, y) != bg
    )
    assert chevron_pixels > 0

