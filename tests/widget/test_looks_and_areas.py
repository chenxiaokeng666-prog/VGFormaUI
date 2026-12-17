"""Named looks and area styles."""
import pytest
from PySide6.QtWidgets import QDialog, QWidget

from vgforma_ui import Button, Card, ProgressRing, Text, ThemeManager, set_area_style
from vgforma_ui.components import _button_style, _style
from vgforma_ui.theme.manager import current_theme

RED, BLUE, GREEN, NAVY = "#d01234", "#1234d0", "#12a034", "#0a1050"


@pytest.fixture
def manager(qapp):
    theme = ThemeManager.install(qapp, preset="mist", mode="light")
    theme.set_reduced_motion(True)
    theme.register_look("brand", {
        "Button": {"background": BLUE, "radius": 4, "states": {"hover": {"background": NAVY}}},
        "Card": {"background": NAVY},
        "ProgressRing": {"fill": BLUE},
    })
    return theme


@pytest.fixture
def host(manager, qtbot):
    widget = QWidget()
    qtbot.addWidget(widget)
    widget.resize(600, 500)
    widget.show()
    return widget


def button_in(parent, **kwargs):
    button = Button("", parent, **kwargs)
    button.setGeometry(20, 20, 220, 56)
    button.show()
    return button


def fill(button):
    button.ensurePolished()
    image = button.grab().toImage()
    ratio = image.devicePixelRatio()
    return image.pixelColor(int(30 * ratio), int(28 * ratio)).name()


def area_in(host, style):
    area = QWidget(host)
    area.setGeometry(0, 0, 400, 400)
    set_area_style(area, style)
    area.show()
    return area


def colors(*layers, state=None):
    """Resolve Button layers, weakest first, the last one as the widget's own style."""
    style = _style.WidgetStyle(_button_style.SCHEMA, layers[-1])
    style._inherited = list(layers[:-1])
    return dict(style.values(current_theme(), state))


# ---- registering ----

@pytest.mark.parametrize(("styles", "message"), [
    ({"Buton": {}}, "Did you mean 'Button'"),
    ({"Button": {"radus": 4}}, "Did you mean 'radius'"),
    ({"Card": {"background": "purpel"}}, "must be a hex colour"),
])
def test_a_bad_look_is_rejected_whole(manager, styles, message):
    with pytest.raises(ValueError, match=message):
        manager.register_look("bad", styles)
    assert "bad" not in manager._looks


def test_names_are_not_reused_by_accident(manager):
    with pytest.raises(ValueError, match="duplicate look"):
        manager.register_look("brand", {"Card": {}})


def test_the_registered_look_is_a_copy(manager):
    styles = {"Card": {"radius": 9}}
    manager.register_look("copy", styles)
    styles["Card"]["radius"] = 99
    assert manager._looks["copy"]["Card"]["radius"] == 9


# ---- look= ----

def test_button_look(host):
    assert fill(button_in(host, look="brand")) == BLUE


def test_card_look_reaches_its_text(host):
    text = Text("Hello")
    card = Card(text, look="brand", parent=host)
    card.show()
    assert "#ffffff" in text.styleSheet()


def test_ring_look(host):
    ring = ProgressRing(host, look="brand")
    assert ring._tokens.color("fill") == BLUE


def test_unknown_look_suggests_the_close_one(manager):
    with pytest.raises(ValueError, match="Did you mean 'brand'"):
        Button(look="brnad")


def test_a_look_without_this_component(manager):
    manager.register_look("cards-only", {"Card": {"radius": 3}})
    with pytest.raises(ValueError, match="has no style for Button"):
        Button(look="cards-only")


def test_set_and_clear_a_look(host):
    button = button_in(host)
    button.set_look("brand")
    assert button.look() == "brand" and fill(button) == BLUE
    button.set_look(None)
    assert button.styleSheet() == ""


def test_a_bad_set_look_keeps_the_old_one(host):
    button = button_in(host, look="brand")
    with pytest.raises(ValueError):
        button.set_look("nope")
    assert button.look() == "brand" and fill(button) == BLUE


def test_replacing_a_look_updates_live_widgets(host, manager):
    button = button_in(host, look="brand")
    manager.register_look("brand", {"Button": {"background": GREEN}}, replace=True)
    assert fill(button) == GREEN


def test_unregistering_returns_widgets_to_the_theme(host, manager):
    button = button_in(host, look="brand")
    manager.unregister_look("brand")
    assert button.styleSheet() == ""


# ---- how layers combine ----

def test_style_wins_over_the_look(host):
    assert fill(button_in(host, look="brand", style={"background": RED})) == RED


def test_keys_the_style_does_not_mention_come_from_the_look(host):
    button = button_in(host, look="brand", style={"font_size": 18})
    assert "border-radius: 4px" in button.styleSheet() and fill(button) == BLUE


def test_a_new_background_drops_the_looks_hover(manager):
    look = {"background": BLUE, "states": {"hover": {"background": NAVY}}}
    assert colors(look, {"background": RED}, state="hover") == {}


def test_a_new_background_drops_the_looks_text_and_border(manager):
    look = {"background": BLUE, "foreground": GREEN, "border": NAVY}
    assert colors(look, {"background": RED}) == {"background": RED}


def test_derived_colours_given_with_the_new_background_stay(manager):
    look = {"background": BLUE, "foreground": GREEN}
    assert colors(look, {"background": RED, "foreground": NAVY}) == {"background": RED, "foreground": NAVY}


def test_a_hover_alone_adds_to_the_look(manager):
    look = {"background": BLUE}
    assert colors(look, {"states": {"hover": {"background": RED}}}, state="hover") == {"background": RED}


def test_a_dark_value_in_the_look_loses_to_a_stronger_layer(manager):
    manager.set_mode("dark")
    look = {"background": BLUE, "modes": {"dark": {"background": NAVY}}}
    assert colors(look, {"background": RED}) == {"background": RED}


# ---- areas ----

def test_area_styles_a_button_inside_it(host):
    area = area_in(host, {"Button": {"background": GREEN}})
    assert fill(button_in(area)) == GREEN


def test_area_by_look_name(host):
    assert fill(button_in(area_in(host, "brand"))) == BLUE


def test_area_leaves_widgets_outside_it_alone(host):
    area_in(host, {"Button": {"background": GREEN}})
    assert button_in(host).styleSheet() == ""


def test_area_set_after_the_widgets_exist(host):
    area = area_in(host, None)
    button = button_in(area)
    set_area_style(area, {"Button": {"background": GREEN}})
    assert fill(button) == GREEN


def test_clearing_an_area(host):
    area = area_in(host, "brand")
    button = button_in(area)
    set_area_style(area, None)
    assert button.styleSheet() == ""


def test_inner_area_wins(host):
    outer = area_in(host, {"Button": {"background": GREEN, "radius": 7}})
    inner = area_in(outer, {"Button": {"background": RED}})
    button = button_in(inner)
    assert fill(button) == RED and "border-radius: 7px" in button.styleSheet()


def test_look_wins_over_the_area(host):
    area = area_in(host, {"Button": {"background": GREEN}})
    assert fill(button_in(area, look="brand")) == BLUE


def test_style_wins_over_the_area(host):
    area = area_in(host, {"Button": {"background": GREEN}})
    assert fill(button_in(area, style={"background": RED})) == RED


def test_moving_a_widget_into_and_out_of_an_area(host):
    area = area_in(host, {"Button": {"background": GREEN}})
    button = button_in(host)
    button.setParent(area)
    button.show()
    assert fill(button) == GREEN
    button.setParent(host)
    button.show()
    assert button.styleSheet() == ""


def test_area_reaches_through_nested_widgets(host):
    area = area_in(host, {"Button": {"background": GREEN}})
    card = Card(parent=area)
    button = Button("")
    card.add(button)
    card.show()
    button.show()
    assert "background-color: #12a034" in button.styleSheet()


def test_area_does_not_reach_a_dialog_opened_inside_it(host, qtbot):
    area = area_in(host, {"Button": {"background": GREEN}})
    dialog = QDialog(area)
    button = button_in(dialog)
    dialog.show()
    assert button.styleSheet() == ""


def test_area_with_a_look_follows_a_replaced_look(host, manager):
    button = button_in(area_in(host, "brand"))
    manager.register_look("brand", {"Button": {"background": GREEN}}, replace=True)
    assert fill(button) == GREEN


def test_a_bad_area_style_keeps_the_previous_one(host):
    area = area_in(host, "brand")
    button = button_in(area)
    with pytest.raises(ValueError):
        set_area_style(area, {"Button": {"nope": 1}})
    assert fill(button) == BLUE


def test_unknown_look_name_for_an_area(host):
    with pytest.raises(ValueError, match="Did you mean 'brand'"):
        area_in(host, "brnad")


def test_high_contrast_ignores_look_colours(host, manager):
    button = button_in(host, look="brand")
    manager.set_preset("high-contrast")
    assert "color" not in button.styleSheet() and "border-radius: 4px" in button.styleSheet()
