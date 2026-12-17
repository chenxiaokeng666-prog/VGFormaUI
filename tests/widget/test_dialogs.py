"""ContentDialog and ConfirmDialog."""
import pytest
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtWidgets import QApplication, QDialog, QVBoxLayout, QWidget

from vgforma_ui import (
    PRESETS,
    Button,
    Column,
    ConfirmDialog,
    ContentDialog,
    FormField,
    Text,
    TextInput,
    ThemeManager,
)
from vgforma_ui.components.dialog import _Scrim
from vgforma_ui.theme.colors import contrast_ratio
from vgforma_ui.theme.manager import current_theme


@pytest.fixture
def window(qapp, qtbot):
    ThemeManager.install(qapp, preset="mist", mode="light")
    widget = QWidget()
    qtbot.addWidget(widget)
    layout = QVBoxLayout(widget)
    widget.opener = Button("Open the dialog")
    layout.addWidget(widget.opener)
    widget.resize(1000, 700)
    widget.show()
    widget.activateWindow()
    qtbot.waitUntil(widget.isActiveWindow)
    widget.opener.setFocus()
    return widget


def _open(qtbot, dialog):
    dialog.open()
    qtbot.waitUntil(dialog.isVisible)
    dialog.activateWindow()
    qtbot.waitUntil(dialog.isActiveWindow)
    return dialog


def _focused(qtbot, widget):
    qtbot.waitUntil(lambda: QApplication.focusWidget() is widget, timeout=1000)
    return True


# ---- ContentDialog ----

def test_primary_accepts(window, qtbot):
    dialog = _open(qtbot, ContentDialog("Save changes?", window))
    with qtbot.waitSignal(dialog.accepted):
        dialog._primary.click()
    assert dialog.choice() == "primary"


def test_cancel_rejects(window, qtbot):
    dialog = _open(qtbot, ContentDialog("Save changes?", window))
    with qtbot.waitSignal(dialog.rejected):
        dialog._cancel.click()
    assert dialog.choice() == "cancel"


def test_escape_rejects(window, qtbot):
    dialog = _open(qtbot, ContentDialog("Save changes?", window))
    with qtbot.waitSignal(dialog.rejected):
        qtbot.keyClick(dialog, Qt.Key.Key_Escape)
    assert dialog.choice() == "cancel"


def test_closing_the_window_rejects(window, qtbot):
    dialog = _open(qtbot, ContentDialog("Save changes?", window))
    dialog.close()
    assert dialog.choice() == "cancel"


def test_secondary_is_neither_accept_nor_reject(window, qtbot):
    dialog = _open(qtbot, ContentDialog("Save changes?", window, secondary_text="Don't save"))
    events = []
    dialog.accepted.connect(lambda: events.append("accepted"))
    dialog.rejected.connect(lambda: events.append("rejected"))
    dialog.secondary_triggered.connect(lambda: events.append("secondary"))
    dialog._secondary.click()
    assert events == ["secondary"] and dialog.choice() == "secondary"


def test_choice_is_empty_again_when_reopened(window, qtbot):
    dialog = _open(qtbot, ContentDialog("Save changes?", window))
    dialog._primary.click()
    _open(qtbot, dialog)
    assert dialog.choice() == ""


def test_disabled_primary_cannot_be_accepted(window, qtbot):
    dialog = ContentDialog("Rename", window)
    dialog.set_primary_enabled(False)
    _open(qtbot, dialog)
    dialog.accept()
    assert dialog.isVisible()


def test_no_cancel_button(window):
    dialog = ContentDialog("Update installed", window, cancel_text="")
    assert dialog._cancel.isHidden()


@pytest.mark.parametrize(("args", "kwargs"), [(("  ",), {}), (("Title",), {"primary_text": " "})])
def test_invalid_text(window, args, kwargs):
    with pytest.raises(ValueError):
        ContentDialog(*args, window, **kwargs)


def test_named_by_title_and_described_by_message(window):
    dialog = ContentDialog("Export photos", window, message="12 photos will be copied.")
    assert dialog.accessibleName() == "Export photos"
    assert dialog.accessibleDescription() == "12 photos will be copied."
    dialog.set_message("8 photos will be copied.")
    assert dialog.accessibleDescription() == "8 photos will be copied."


def test_modality(window):
    assert ContentDialog("Over a window", window).windowModality() == Qt.WindowModality.WindowModal
    assert ContentDialog("On its own").windowModality() == Qt.WindowModality.ApplicationModal


def test_focus_starts_on_the_primary_button(window, qtbot):
    dialog = _open(qtbot, ContentDialog("Update installed", window))
    assert _focused(qtbot, dialog._primary)


def test_focus_starts_in_the_content(window, qtbot):
    dialog = ContentDialog("Rename", window)
    field = TextInput()
    dialog.set_content(FormField("Name", field))
    _open(qtbot, dialog)
    assert _focused(qtbot, field)


def test_tab_stays_inside_the_dialog(window, qtbot):
    dialog = _open(qtbot, ContentDialog("Save changes?", window, secondary_text="Don't save"))
    for _ in range(7):
        qtbot.keyClick(QApplication.focusWidget() or dialog, Qt.Key.Key_Tab)
        focus = QApplication.focusWidget()
        assert focus is None or focus.window() is dialog


def test_focus_returns_to_the_opener(window, qtbot):
    dialog = _open(qtbot, ContentDialog("Save changes?", window))
    dialog.reject()
    window.activateWindow()
    qtbot.waitUntil(window.isActiveWindow)
    assert _focused(qtbot, window.opener)


def test_replacing_the_content(window):
    dialog = ContentDialog("Options", window)
    first, second = Text("First"), Text("Second")
    dialog.set_content(first)
    dialog.set_content(second)
    assert dialog.content() is second and first.isHidden()


# ---- dimming and placement ----

def _scrims(window):
    return [w for w in window.findChildren(_Scrim) if w.isVisible()]


def test_window_is_dimmed_only_while_open(window, qtbot):
    assert _scrims(window) == []
    dialog = _open(qtbot, ContentDialog("Save changes?", window))
    scrims = _scrims(window)
    assert len(scrims) == 1 and scrims[0].geometry() == window.rect()
    dialog.reject()
    assert _scrims(window) == []


def test_reopening_does_not_stack_scrims(window, qtbot):
    dialog = ContentDialog("Save changes?", window)
    for _ in range(3):
        _open(qtbot, dialog)
        assert len(_scrims(window)) == 1
        dialog.reject()


def test_scrim_follows_a_resize(window, qtbot):
    _open(qtbot, ContentDialog("Save changes?", window))
    window.resize(800, 560)
    qtbot.waitUntil(lambda: _scrims(window)[0].geometry() == QRect(0, 0, 800, 560))


def _offset(dialog, window):
    area = QRect(window.mapToGlobal(QPoint(0, 0)), window.size())
    return dialog.geometry().center() - area.center()


def test_centred_on_the_parent_window(window, qtbot):
    dialog = _open(qtbot, ContentDialog("Save changes?", window, message="Your edits are not saved yet."))
    qtbot.waitUntil(lambda: _offset(dialog, window).manhattanLength() <= 3)


def test_stays_centred_when_the_window_resizes(window, qtbot):
    dialog = _open(qtbot, ContentDialog("Save changes?", window))
    window.resize(760, 520)
    qtbot.waitUntil(lambda: _offset(dialog, window).manhattanLength() <= 3)


def test_fits_a_narrow_window(window, qtbot):
    window.resize(340, 600)
    qtbot.wait(30)
    dialog = _open(qtbot, ContentDialog("Save changes?", window, message="Your edits are not saved yet."))
    margin = current_theme().control("dialog").metric("margin")
    assert dialog.width() <= window.width() - 2 * margin


def test_long_content_scrolls_and_the_buttons_stay(window, qtbot):
    window.resize(900, 420)
    qtbot.wait(30)
    dialog = ContentDialog("Licences", window)
    dialog.set_content(Column(*(Text(f"Line {n}") for n in range(120))))
    _open(qtbot, dialog)
    qtbot.wait(50)
    assert dialog.height() <= window.height()
    assert dialog._scroll.verticalScrollBar().maximum() > 0
    assert dialog.rect().contains(dialog._primary.geometry())


def test_grows_when_the_message_does(window, qtbot):
    dialog = _open(qtbot, ContentDialog("Importing", window, message="Short."))
    before = dialog.height()
    dialog.set_message("A much longer explanation of what happened. " * 8)
    qtbot.waitUntil(lambda: dialog.height() > before + 40)


@pytest.mark.parametrize("mode", ["light", "dark"])
@pytest.mark.parametrize("preset", PRESETS)
def test_text_contrast_in_every_preset(qapp, preset, mode):
    ThemeManager.install(qapp, preset=preset, mode=mode)
    theme = current_theme()
    assert contrast_ratio(theme.color("text"), theme.control("dialog").color("background")) >= 4.5


# ---- ConfirmDialog ----

def test_confirm_text_is_required(window):
    with pytest.raises(TypeError):
        ConfirmDialog("Delete?", window)
    with pytest.raises(ValueError):
        ConfirmDialog("Delete?", window, confirm_text=" ")


def test_a_confirmation_always_has_cancel(window):
    with pytest.raises(ValueError):
        ConfirmDialog("Delete?", window, confirm_text="Delete", cancel_text="")


def test_ordinary_confirmation_focuses_confirm(window, qtbot):
    dialog = _open(qtbot, ConfirmDialog("Publish?", window, confirm_text="Publish"))
    assert _focused(qtbot, dialog._primary)


def test_danger_opens_on_cancel(window, qtbot):
    dialog = _open(qtbot, ConfirmDialog("Delete?", window, confirm_text="Delete", danger=True))
    assert dialog._primary.variant() == "danger"
    assert _focused(qtbot, dialog._cancel)


def test_enter_straight_after_opening_a_danger_dialog_cancels(window, qtbot):
    dialog = _open(qtbot, ConfirmDialog("Delete?", window, confirm_text="Delete", danger=True))
    _focused(qtbot, dialog._cancel)
    qtbot.keyClick(dialog._cancel, Qt.Key.Key_Return)
    assert dialog.result() == QDialog.DialogCode.Rejected and dialog.choice() == "cancel"


@pytest.fixture
def typed(window, qtbot):
    dialog = ConfirmDialog("Rebuild the index?", window, confirm_text="Rebuild", danger=True,
                           type_to_confirm="REINDEX")
    return _open(qtbot, dialog)


def test_typed_focuses_the_field(typed, qtbot):
    assert _focused(qtbot, typed._field)


@pytest.mark.parametrize(("text", "enabled"), [
    ("", False), ("REIN", False), ("reindex", False), ("REINDEX!", False), ("REINDEX", True), ("  REINDEX ", True),
])
def test_typed_matching(typed, text, enabled):
    typed._field.setText(text)
    assert typed.is_primary_enabled() is enabled


def test_accept_from_code_does_nothing_before_the_text_matches(typed):
    typed.accept()
    assert typed.isVisible() and typed.choice() == ""


def test_the_caller_cannot_enable_confirm_past_the_check(typed):
    typed.set_primary_enabled(True)
    assert not typed.is_primary_enabled()


def test_accept_is_refused_even_if_the_button_is_forced_on(typed):
    typed._primary.setEnabled(True)
    typed.accept()
    assert typed.isVisible()


def test_enter_in_the_field_does_nothing_until_it_matches(typed, qtbot):
    typed._field.setText("REIND")
    qtbot.keyClick(typed._field, Qt.Key.Key_Return)
    assert typed.isVisible() and typed.choice() == ""
    typed._field.setText("REINDEX")
    qtbot.keyClick(typed._field, Qt.Key.Key_Return)
    assert not typed.isVisible() and typed.choice() == "primary"


def test_typed_text_is_cleared_on_reopening(typed, qtbot):
    typed._field.setText("REINDEX")
    typed.reject()
    _open(qtbot, typed)
    assert typed._field.text() == "" and not typed.is_primary_enabled()


def test_typed_field_is_labelled(typed):
    assert typed._field.accessibleName() == "Type REINDEX to confirm"


def test_typed_owns_its_content_area(typed):
    with pytest.raises(RuntimeError):
        typed.set_content(Text("Something else"))
