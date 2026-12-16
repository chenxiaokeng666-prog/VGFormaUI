import pytest
from PySide6.QtCore import Qt

from vgforma_ui import (
    Button,
    Card,
    Column,
    FormField,
    Gap,
    Page,
    Row,
    Spacer,
    Text,
    TextInput,
    ThemeManager,
    current_theme,
)


def test_button_rejects_unknown_options():
    with pytest.raises(ValueError, match="variant"):
        Button("x", variant="fancy")
    with pytest.raises(ValueError, match="size"):
        Button("x", size="xl")


def test_button_click_emits_once(qtbot):
    b = Button("Save")
    qtbot.addWidget(b)
    clicks = []
    b.clicked.connect(lambda *_: clicks.append(1))
    qtbot.mouseClick(b, Qt.MouseButton.LeftButton)
    assert clicks == [1]


@pytest.mark.parametrize("size", ["sm", "md", "lg"])
def test_button_minimum_height_from_tokens(qtbot, size):
    b = Button("Go", size=size)
    qtbot.addWidget(b)
    assert b.minimumHeight() == current_theme().control_height(size)


def test_button_loading_blocks_activation_and_keeps_size(qtbot):
    b = Button("Save changes")
    qtbot.addWidget(b)
    b.show()
    size_before = b.sizeHint()
    clicks = []
    b.clicked.connect(lambda *_: clicks.append(1))
    states = []
    b.loading_changed.connect(states.append)

    b.set_loading(True)
    qtbot.mouseClick(b, Qt.MouseButton.LeftButton)
    b.setFocus()
    qtbot.keyClick(b, Qt.Key.Key_Space)
    assert clicks == []
    assert b.sizeHint() == size_before
    assert b.accessibleDescription() == "Busy"
    assert b.text() == "Save changes"
    b.grab()  # paints the spinner path without error

    b.set_loading(False)
    qtbot.mouseClick(b, Qt.MouseButton.LeftButton)
    assert clicks == [1]
    assert states == [True, False]
    assert b.accessibleDescription() == ""


@pytest.mark.parametrize("size", ["sm", "md", "lg"])
def test_button_size_rules_match(qapp, qtbot, size):
    """Regression: the size rule must actually match (a property named `size` silently never did)."""
    t = ThemeManager.install(qapp, mode="light").snapshot
    b = Button("Primary", size=size)
    qtbot.addWidget(b)
    b.ensurePolished()
    text_width = b.fontMetrics().horizontalAdvance("Primary")
    pad = t.space({"sm": 3, "md": 4, "lg": 5}[size])
    assert b.sizeHint().width() >= text_width + 2 * pad


def test_set_props_refuses_builtin_qt_property(qtbot):
    from PySide6.QtWidgets import QWidget

    from vgforma_ui.components._base import set_props

    w = QWidget()
    qtbot.addWidget(w)
    with pytest.raises(ValueError, match="built-in"):
        set_props(w, size="md")


def test_button_variant_change_updates_property(qtbot):
    b = Button("Delete", variant="outline")
    qtbot.addWidget(b)
    b.set_variant("danger")
    assert b.property("variant") == "danger"
    assert b.variant() == "danger"


def test_text_input_error_state(qtbot):
    field = TextInput(placeholder="Code")
    qtbot.addWidget(field)
    field.setAccessibleDescription("Letters and digits")
    with qtbot.waitSignal(field.error_changed):
        field.set_error("Too short")
    assert field.property("invalid") == "true"
    assert field.accessibleDescription() == "Too short"
    field.set_error(None)
    assert field.property("invalid") == "false"
    assert field.accessibleDescription() == "Letters and digits"


def test_form_field_error_is_text_and_keeps_height(qtbot):
    control = TextInput()
    field = FormField("Design code", control, help="Letters only")
    qtbot.addWidget(field)
    field.show()
    height_before = field.sizeHint().height()
    assert control.accessibleName() == "Design code"
    field.set_error("Use letters only")
    assert field.message.text() == "Use letters only"
    assert field.message.variant() == "error"
    assert control.error() == "Use letters only"
    assert field.sizeHint().height() == height_before
    field.set_error(None)
    assert field.message.text() == "Letters only"


def test_text_is_plain_by_default(qtbot):
    t = Text("<b>bold</b>")
    qtbot.addWidget(t)
    assert t.textFormat() == Qt.TextFormat.PlainText
    with pytest.raises(ValueError):
        Text("x", variant="huge")


def test_row_gap_and_padding_follow_theme(qapp, qtbot):
    row = Row(Text("a"), Gap(4), Spacer(), Text("b"), gap=3, padding=2)
    qtbot.addWidget(row)
    assert row.box().spacing() == 12
    assert row.box().contentsMargins().left() == 8
    ThemeManager.install(qapp, mode="light").set_overrides({"spacing.3": 10, "spacing.4": 18})
    assert row.box().spacing() == 10
    assert row.box().itemAt(1).spacerItem().sizeHint().width() == 18


def test_layout_rejects_bad_children_and_steps(qtbot):
    with pytest.raises(TypeError):
        Column("not a widget")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        Row(gap=7)


def test_card_header_body_footer(qtbot):
    footer = Row(Spacer(), Button("Save"))
    card = Card(Text("Body"), header="Storage", footer=footer)
    qtbot.addWidget(card)
    assert isinstance(card.header(), Text)
    assert card.header().text() == "Storage"
    assert card.layout().itemAt(card.layout().count() - 1).widget() is footer


def test_page_and_card_render_in_both_modes(qapp, qtbot):
    theme = ThemeManager.install(qapp, mode="light")
    page = Page(Column(Card(Text("x"), header="h"), Button("b"), TextInput("t")))
    qtbot.addWidget(page)
    page.resize(400, 300)
    page.show()
    light = page.grab().toImage().pixelColor(2, 2)
    theme.set_mode("dark")
    dark = page.grab().toImage().pixelColor(2, 2)
    assert light.lightness() > dark.lightness()
