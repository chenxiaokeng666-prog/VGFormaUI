"""Per-widget style overrides on Button."""
import sys

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QIcon, QKeySequence
from PySide6.QtWidgets import QDialog, QWidget

from vgforma_ui import Button, ButtonAppearance, ThemeManager
from vgforma_ui.components import _button_style, _style
from vgforma_ui.theme.colors import contrast_ratio
from vgforma_ui.theme.manager import current_theme

RED, BLUE, GREEN, PALE = "#d01234", "#1234d0", "#12a034", "#fdf3c4"


@pytest.fixture
def manager(qapp):
    theme = ThemeManager.install(qapp, preset="mist", mode="light")
    theme.set_reduced_motion(True)
    return theme


@pytest.fixture
def host(manager, qtbot):
    widget = QWidget()
    qtbot.addWidget(widget)
    widget.resize(600, 500)
    widget.show()
    return widget


def make(host, style=None, text="", **kwargs):
    button = Button(text, host, style=style, **kwargs)
    button.setGeometry(20, 20, 220, 56)
    button.show()
    button.ensurePolished()
    return button


def fill(button):
    image = button.grab().toImage()
    ratio = image.devicePixelRatio()
    return image.pixelColor(int(30 * ratio), int(28 * ratio)).name()


def looks(style, variant="primary"):
    return _button_style.colors(_style.WidgetStyle(_button_style.SCHEMA, style), current_theme(), variant)


# ---- validation ----

@pytest.mark.parametrize(("style", "message"), [
    ({"gap": 4}, "Button does not support"),
    ({"radus": 4}, "Did you mean 'radius'"),
    ({"states": {"hover": {"padding": 9}}}, "cannot change with state"),
    ({"states": {"focus": {"font_size": 20}}}, "cannot change with state"),
    ({"states": {"selected": {"background": RED}}}, "Button has no state"),
])
def test_rejects(manager, style, message):
    with pytest.raises(ValueError, match=message):
        Button(style=style)


def test_a_bad_replacement_keeps_the_previous_style(host):
    button = make(host, {"background": RED})
    sheet = button.styleSheet()
    with pytest.raises(ValueError):
        button.set_style_overrides({"background": "nope"})
    assert button.styleSheet() == sheet
    assert button.style_overrides() == {"background": RED}


# ---- derived colours ----

@pytest.mark.parametrize("background", [RED, BLUE, PALE, "#101010", "#ffffff"])
def test_derived_text_is_readable_in_every_state(manager, background):
    for state, look in looks({"background": background}).items():
        if state in ("", "hover", "pressed", "checked"):
            assert contrast_ratio(look["foreground"], look["background"]) >= 3, (state, look)


def test_hover_and_pressed_follow_the_new_background(manager):
    result = looks({"background": BLUE})
    assert result["hover"]["background"] not in (BLUE, current_theme().color("accent_hover"))
    assert result["pressed"]["background"] != result["hover"]["background"]


def test_given_state_colours_win(manager):
    result = looks({"background": BLUE, "states": {"hover": {"background": GREEN}}})
    assert result["hover"]["background"] == GREEN


def test_given_foreground_holds_across_states(manager):
    result = looks({"background": BLUE, "foreground": PALE})
    assert {result[s]["foreground"] for s in ("", "hover", "pressed", "checked")} == {PALE}


def test_translucent_fill_gets_stronger_on_hover(manager):
    result = looks({"background": "#d0123420"})
    assert result["hover"]["background"] == "#d0123434"


def test_transparent_fill_still_shows_hover(manager):
    result = looks({"background": "transparent"})
    assert not result["hover"]["background"].endswith("00")


def test_foreground_alone_leaves_fills_to_the_theme(manager):
    result = looks({"foreground": RED})
    assert all("background" not in look for look in result.values())


def test_a_hover_colour_alone_touches_nothing_else(manager):
    assert set(looks({"states": {"hover": {"background": RED}}})) == {"hover"}


def test_theme_hover_for_the_variant_does_not_survive(manager):
    manager.load_theme({"schema_version": 2, "id": "t", "extends": "mist",
                        "components": {"button": {"primary": {"hover": GREEN}}}})
    assert looks({"background": BLUE})["hover"]["background"] != GREEN


# ---- on the widget ----

def test_background_is_painted(host):
    assert fill(make(host, {"background": RED})) == RED


@pytest.mark.parametrize("variant", ["primary", "secondary", "outline", "ghost", "danger", "soft"])
def test_every_variant_takes_a_background(host, variant):
    assert fill(make(host, {"background": GREEN}, variant=variant)) == GREEN


def test_a_toned_button_takes_a_background(host):
    assert fill(make(host, {"background": GREEN}, tone="danger")) == GREEN


def test_disabled_looks_disabled(host):
    button = make(host, {"background": RED})
    button.setEnabled(False)
    assert fill(button) != RED


def test_disabled_colour_can_be_given(host):
    button = make(host, {"background": RED, "states": {"disabled": {"background": BLUE}}})
    button.setEnabled(False)
    assert fill(button) == BLUE


def test_checked_colour(host):
    button = make(host, {"background": RED, "states": {"checked": {"background": GREEN}}}, variant="outline")
    button.setCheckable(True)
    button.setChecked(True)
    assert fill(button) == GREEN


def test_one_button_does_not_style_another(host):
    plain = make(host)
    before = fill(plain)
    make(host, {"background": GREEN})
    assert fill(plain) == before and plain.styleSheet() == ""


def test_clearing_is_identical_to_never_styled(host):
    plain = make(host, text="Save")
    expected = plain.grab().toImage()
    plain.hide()
    button = make(host, {"background": RED, "radius": 24, "padding": 30, "font_size": 20}, text="Save")
    button.set_style_overrides(None)
    button.ensurePolished()
    assert button.styleSheet() == ""
    assert button.grab().toImage() == expected


def test_padding_and_font_size_change_the_size_hint(host):
    button = make(host, text="Save")
    before = button.sizeHint().width()
    button.set_style_overrides({"padding": 80})
    assert button.sizeHint().width() > before + 60
    button.set_style_overrides({"font_size": 40})
    assert button.sizeHint().width() > before


def test_focus_does_not_change_the_size(host):
    button = make(host, {"padding": 24, "border_width": 1}, text="Save")
    sheet = button.styleSheet()
    assert "border-width: 2px; padding: 0px 23px" in sheet


# ---- behaviour stays Qt's ----

@pytest.mark.skipif(sys.platform == "darwin", reason="macOS disables widget mnemonics by default")
def test_mnemonic(host):
    button = make(host, {"background": RED}, text="&Save")
    assert button.shortcut() == QKeySequence("Alt+S")


def test_click_and_space(host, qtbot):
    button = make(host, {"background": RED}, text="Save")
    clicks = []
    button.clicked.connect(lambda: clicks.append(1))
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton, pos=QPoint(10, 10))
    qtbot.keyClick(button, Qt.Key.Key_Space)
    assert len(clicks) == 2


def test_default_button_in_a_dialog(manager, qtbot):
    dialog = QDialog()
    qtbot.addWidget(dialog)
    button = Button("OK", dialog, style={"background": RED})
    button.setDefault(True)
    clicks = []
    button.clicked.connect(lambda: clicks.append(1))
    dialog.show()
    qtbot.keyClick(dialog, Qt.Key.Key_Return)
    assert clicks == [1]


def test_right_to_left_is_untouched(host):
    button = make(host, {"background": RED}, text="Save")
    button.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    assert button.layoutDirection() == Qt.LayoutDirection.RightToLeft
    assert "direction" not in button.styleSheet()


def test_loading_keeps_size_and_blocks_clicks(host, qtbot):
    button = make(host, {"background": RED}, text="Save")
    before = button.sizeHint()
    clicks = []
    button.clicked.connect(lambda: clicks.append(1))
    button.set_loading(True)
    assert button.sizeHint() == before
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
    assert clicks == [] and fill(button) == RED


def test_spinner_uses_the_buttons_text_colour(host):
    button = make(host, {"background": RED, "foreground": PALE})
    assert button._spinner_color(current_theme()) == PALE


def icon_colors(button, mode=QIcon.Mode.Normal):
    image = button.icon().pixmap(48, 48, mode).toImage()
    found = set()
    for x in range(image.width()):
        for y in range(image.height()):
            color = image.pixelColor(x, y)
            if color.alpha() == 255:
                found.add(color.name())
    return found


def test_named_icon_takes_the_text_colour(host):
    button = make(host, {"background": RED, "foreground": GREEN}, text="Stop", icon="stop")
    assert GREEN in icon_colors(button)


def test_named_icon_takes_the_disabled_text_colour(host):
    button = make(host, {"background": RED, "states": {"disabled": {"foreground": BLUE}}}, text="Stop", icon="stop")
    assert BLUE in icon_colors(button, QIcon.Mode.Disabled)


# ---- theme, mode, contrast, ownership ----

def test_dark_mode_value(host, manager):
    button = make(host, {"background": RED, "modes": {"dark": {"background": BLUE}}})
    manager.set_mode("dark")
    assert fill(button) == BLUE
    manager.set_mode("light")
    assert fill(button) == RED


def test_theme_colour_names_follow_the_theme(host, manager):
    button = make(host, {"background": "success"})
    manager.set_mode("dark")
    assert fill(button) == current_theme().color("success").lower()[:7]


def test_high_contrast_drops_colours_and_keeps_sizes(host, manager):
    button = make(host, {"background": RED, "radius": 3})
    manager.set_preset("high-contrast")
    assert "color" not in button.styleSheet() and "border-radius: 3px" in button.styleSheet()


def test_variant_and_size_changes_rebuild_the_sheet(host):
    button = make(host, {"border_width": 1})
    before = button.styleSheet()
    button.set_size("lg")
    assert button.styleSheet() != before


def test_app_style_sheet_is_left_alone(host):
    button = make(host)
    button.setStyleSheet("color: red;")
    button.set_style_overrides({"background": BLUE})
    assert button.styleSheet() == "color: red;"


def test_works_with_appearance(host, manager):
    button = make(host, {"background": RED}, appearance=ButtonAppearance(font_weight=300))
    assert "font-weight:300" in button.styleSheet() and fill(button) == RED
    button.set_style_overrides(None)
    assert button.styleSheet() == ButtonAppearance(font_weight=300).stylesheet(current_theme())


@pytest.mark.parametrize("radius", [22, 999])
def test_a_radius_beyond_half_the_height_is_a_pill(host, radius):
    button = make(host, {"background": RED, "radius": radius})
    button.setFixedSize(220, button.minimumHeight() + 4)
    half = current_theme().control("button.primary").metric("height_md") // 2
    assert f"border-radius: {half}px" in button.styleSheet()
    image = host.grab().toImage()  # the button's own grab fills its corners with its palette
    assert image.pixelColor(21, 21).name() != RED
    assert image.pixelColor(50, 38).name() == RED


def test_icon_gap_widens_and_paints_cleanly(host):
    plain = make(host, text="Search")
    with_icon = make(host, text="Search", icon="search")
    assert with_icon.sizeHint().width() > plain.sizeHint().width()
    assert with_icon._icon_gap() == current_theme().control("button.primary").metric("icon_gap")
    assert not host.grab().toImage().isNull()
