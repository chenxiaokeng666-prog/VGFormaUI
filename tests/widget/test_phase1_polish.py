import pytest
from PySide6.QtCore import QEvent, QRect, Qt, QVariantAnimation
from PySide6.QtGui import QFocusEvent, QImage, QPainter
from PySide6.QtWidgets import QApplication, QLineEdit, QListView, QPushButton, QStyle, QStyleOptionViewItem

from vgforma_ui import (
    Button,
    Checkbox,
    ComboBox,
    ListItem,
    ProgressBar,
    SequenceProvider,
    TextInput,
    ThemeManager,
    Tooltip,
    VirtualList,
)
from vgforma_ui.components import button as button_module
from vgforma_ui.styles.qss import _state_color
from vgforma_ui.theme.colors import luminance, rgba
from vgforma_ui.theme.manager import current_theme


def custom_theme():
    return {
        "schema_version": 2,
        "id": "custom",
        "extends": "mist",
        "components": {
            "input": {"border": "#334455", "background": "#445566", "radius": 0, "foreground": "#FF0000B0"},
            "button": {"test": {"background": "#00336680"}},
        },
    }


def test_combo_frame_takes_input_tokens(qapp, qtbot):
    ThemeManager.install(qapp, theme=custom_theme(), mode="light")
    combo = ComboBox("Output", ["One"])
    qtbot.addWidget(combo)
    combo.resize(200, 36)
    image = combo.grab().toImage()
    assert image.pixelColor(100, 0).name() == "#334455"
    assert image.pixelColor(100, 5).name() == "#445566"
    assert image.pixelColor(1, 1).name() == "#445566"


@pytest.mark.parametrize("mode", ("light", "dark"))
def test_derived_hover_adjusts_for_mode_and_keeps_alpha(qapp, mode):
    theme = ThemeManager.install(qapp, theme=custom_theme(), mode=mode)
    base = "#00336680"
    hover = _state_color(theme.snapshot, base, 108)
    assert rgba(hover)[3] == 128
    assert (luminance(hover) > luminance(base)) == (mode == "dark")
    assert theme.snapshot.mode == mode
    assert f"rgba({', '.join(map(str, rgba(hover)))})" in qapp.styleSheet()


def test_loading_spinner_uses_active_fallback(qapp, qtbot, monkeypatch):
    theme = ThemeManager.install(qapp, theme=custom_theme(), mode="light")
    button = Button("Save", variant="test")
    qtbot.addWidget(button)
    button.set_loading(True)
    theme.set_preset("mist")
    seen = []
    original = button_module.button_ink

    def record(t, variant, tone=""):
        seen.append(variant)
        return original(t, variant, tone)

    monkeypatch.setattr(button_module, "button_ink", record)
    button.grab()
    assert seen == ["secondary"] and button.variant() == "test"


def test_text_input_repolishes_size_and_leaves_host_fields_alone(qapp, qtbot):
    qapp.setStyleSheet('QLineEdit[vgf_size="lg"] { padding-left: 35px; }')
    ThemeManager.install(qapp, host_overrides=True)
    control = TextInput()
    plain = QLineEdit()
    for item in (control, plain):
        qtbot.addWidget(item)
        item.show()
    original = control.sizeHint().width()
    control.set_size("lg")
    assert control.sizeHint().width() > original
    assert plain.property("vgf_size") is None


def test_choice_uses_minimal_without_manager(qapp, qtbot):
    control = Checkbox("Checked", state=Qt.CheckState.Checked)
    qtbot.addWidget(control)
    control.resize(180, 36)
    image = control.grab().toImage()
    accent = current_theme().color("accent").lower()
    assert any(image.pixelColor(x, y).name() == accent for x in range(16) for y in range(36))


def test_tooltip_hover_then_keyboard_focus(qapp, qtbot):
    ThemeManager.install(qapp)
    owner = QPushButton("Open")
    qtbot.addWidget(owner)
    owner.move(200, 180)
    owner.show()
    tooltip = Tooltip(owner, "Open a collection", delay=0)
    QApplication.sendEvent(owner, QEvent(QEvent.Type.Enter))
    qtbot.waitUntil(tooltip.is_visible)
    QApplication.sendEvent(owner, QFocusEvent(QEvent.Type.FocusIn, Qt.FocusReason.TabFocusReason))
    QApplication.sendEvent(owner, QEvent(QEvent.Type.Leave))
    assert tooltip.is_visible()
    QApplication.sendEvent(owner, QFocusEvent(QEvent.Type.FocusOut))
    assert not tooltip.is_visible()


def test_progress_native_property_updates_before_next_paint(qapp, qtbot):
    ThemeManager.install(qapp)
    bar = ProgressBar()
    qtbot.addWidget(bar)
    bar.show()
    bar.setRange(0, 0)
    assert bar._motion.state() == QVariantAnimation.State.Running
    bar.setProperty("maximum", 100)
    qtbot.waitUntil(lambda: bar._motion.state() == QVariantAnimation.State.Stopped)
    bar.setValue(50)
    assert bar._fill.state() == QVariantAnimation.State.Running
    bar.setDisabled(True)
    assert bar._fill.state() == QVariantAnimation.State.Stopped


def test_virtual_list_draws_inset_round_selection_and_focus(qapp, qtbot):
    theme = ThemeManager.install(qapp, preset="mist", mode="dark")
    rows = SequenceProvider([ListItem(str(i), str(i)) for i in range(100)])
    view = VirtualList(rows)
    qtbot.addWidget(view)
    view.list_model().fetchMore()
    option = QStyleOptionViewItem()
    option.rect = QRect(0, 0, 200, 40)
    option.state = QStyle.StateFlag.State_Enabled | QStyle.StateFlag.State_Selected | QStyle.StateFlag.State_HasFocus
    image = QImage(200, 40, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    with QPainter(image) as painter:
        view.itemDelegate().paint(painter, option, view.model().index(0, 0))
    assert image.pixelColor(0, 0).alpha() == 0
    assert image.pixelColor(150, 20).name() == theme.snapshot.color("selection").lower()
    assert image.pixelColor(150, 2).name() == theme.snapshot.color("focus").lower()


def test_scrollbar_rule_is_scoped_to_library_areas(qapp, qtbot):
    theme = ThemeManager.install(qapp, preset="mist", mode="dark")
    plain = QListView()
    view = VirtualList(SequenceProvider([ListItem(str(i), str(i)) for i in range(100)]))
    view.list_model().fetchMore()
    for widget in (plain, view):
        qtbot.addWidget(widget)
        widget.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        widget.move(150, 150)
        widget.resize(240, 140)
        widget.show()
    color = theme.snapshot.color("control_border").lower()

    def handle_color(widget):
        bar = widget.verticalScrollBar()
        QApplication.processEvents()
        image = bar.grab().toImage()
        return {image.pixelColor(image.width() // 2, y).name() for y in range(image.height())}

    assert color in handle_color(view)
    assert color not in handle_color(plain)
