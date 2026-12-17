from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QWidget

from vgforma_ui import PRESETS, Icon, Separator, SettingsExpander, Text, ThemeError, ThemeManager, themed_icon
from vgforma_ui.theme.schema import parse_document

_SAMPLE = Path(__file__).parents[2] / "docs" / "examples" / "text-dividers-icons.json"


def colors_in(image):
    return {image.pixelColor(x, y).name() for x in range(image.width()) for y in range(image.height())
            if image.pixelColor(x, y).alpha() == 255}


@pytest.mark.parametrize("preset", PRESETS)
def test_base_defaults_keep_current_typography_and_geometry(qapp, preset):
    manager = ThemeManager.install(qapp, preset=preset, mode="dark")
    theme = manager.snapshot
    text = theme.control("text")
    assert text.metric("display_size") == theme.font_size("3xl")
    assert text.metric("title_weight") == 600
    assert text.color("muted_foreground") == theme.color("muted_text")
    assert theme.control("separator").metric("thickness") == 1
    assert theme.control("separator").color("color") == theme.color("border")
    assert theme.control("icon").metric("size") == theme.font_size("xl")


def test_text_variant_and_content_survive_schema_two_overrides(qapp, qtbot):
    manager = ThemeManager.install(qapp, preset="mist", mode="light")
    text = Text("<b>Collection</b>", variant="display", selectable=True)
    plain = QWidget()
    for widget in (text, plain):
        qtbot.addWidget(widget)
    manager.load_theme(parse_document(_SAMPLE.read_bytes()))
    text.ensurePolished()
    assert text.font().pixelSize() == 36
    assert text.font().weight() == QFont.Weight.Bold
    assert text.textFormat() == Qt.TextFormat.PlainText and text.text() == "<b>Collection</b>"
    assert text.textInteractionFlags() & Qt.TextInteractionFlag.TextSelectableByKeyboard
    assert plain.property("vgf") is None
    text.set_variant("heading")
    assert text.font().pixelSize() == 19
    assert manager.snapshot.control("text").color("title_foreground") == manager.snapshot.color("accent")


def test_standalone_icon_tokens_keep_explicit_and_qicon_roles(qapp, qtbot):
    manager = ThemeManager.install(qapp, preset="mist", mode="light")
    icon, explicit = Icon("menu"), Icon("menu", role="text")
    qtbot.addWidget(icon)
    qtbot.addWidget(explicit)
    action_image = themed_icon("menu")
    old_pixels = colors_in(action_image.pixmap(24, 24).toImage())
    manager.load_theme(parse_document(_SAMPLE.read_bytes()))
    assert icon.width() == explicit.width() == 22
    accent = manager.snapshot.color("accent").lower()
    text = manager.snapshot.color("text").lower()
    assert accent in colors_in(icon.grab().toImage())
    assert text in colors_in(explicit.grab().toImage())
    assert colors_in(action_image.pixmap(24, 24).toImage()) == old_pixels
    icon.setDisabled(True)
    assert manager.snapshot.color("muted_text").lower() in colors_in(icon.grab().toImage())


def test_separator_theme_resize_leaves_expander_divider_independent(qapp, qtbot):
    manager = ThemeManager.install(qapp, preset="mist")
    horizontal, vertical = Separator(), Separator(vertical=True)
    expander = SettingsExpander("Options", QWidget(), expanded=True)
    for widget in (horizontal, vertical, expander):
        qtbot.addWidget(widget)
    assert horizontal.height() == vertical.width() == 1
    document = parse_document(_SAMPLE.read_bytes())
    document["components"]["settings_expander"] = {"separator_width": 3}
    manager.load_theme(document)
    assert horizontal.height() == vertical.width() == 2
    assert expander._separator.height() == 3
    assert manager.snapshot.control("separator").color("color") == manager.snapshot.color("control_border")
    manager.set_preset("mist")
    assert horizontal.height() == vertical.width() == expander._separator.height() == 1


@pytest.mark.parametrize(("kind", "field", "value"), [
    ("text", "display_size", 0),
    ("text", "heading_weight", 901),
    ("separator", "thickness", True),
    ("icon", "foreground", "@extra.missing"),
])
def test_invalid_base_tokens_leave_active_theme_intact(qapp, kind, field, value):
    manager = ThemeManager.install(qapp)
    snapshot = manager.snapshot
    with pytest.raises(ThemeError) as error:
        manager.load_theme({
            "schema_version": 2, "id": "invalid-base", "extends": "mist",
            "components": {kind: {field: value}},
        })
    assert error.value.path == f"$.components.{kind}.{field}"
    assert manager.snapshot is snapshot
