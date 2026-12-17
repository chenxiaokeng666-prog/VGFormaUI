"""Button, TextInput and Card read resolved component tokens."""
import pytest

from vgforma_ui import Button, Card, TextInput, ThemeError, ThemeManager


def _install(qapp, components, **extra):
    document = {"schema_version": 2, "id": "custom", "extends": "minimal", "components": components, **extra}
    return ThemeManager.install(qapp, theme=document)


def test_custom_foreground_survives_hover_and_press(qapp):
    manager = _install(qapp, {"button": {"secondary": {"foreground": "#AA2200"}}})
    button = manager.snapshot.control("button.secondary")
    assert button.color("foreground") == button.color("hover_foreground") == "#AA2200"
    assert button.color("pressed_foreground") == "#AA2200"


def test_custom_background_owns_its_hover_and_pressed_border(qapp):
    manager = _install(qapp, {"button": {"primary": {"background": "#6551A4"}}})
    button = manager.snapshot.control("button.primary")
    assert button.color("hover_border") == button.color("hover")
    assert button.color("pressed_border") == button.color("pressed")


def test_custom_border_applies_to_every_state(qapp):
    manager = _install(qapp, {"button": {"secondary": {"border": "#11AA55"}}})
    button = manager.snapshot.control("button.secondary")
    assert {button.color(k) for k in ("border", "hover_border", "pressed_border")} == {"#11AA55"}


def test_explicit_state_fields_win(qapp):
    fields = {"background": "#6551A4", "foreground": "#FFFFFF", "hover_border": "#010203",
              "pressed_foreground": "#040506"}
    button = _install(qapp, {"button": {"primary": fields}}).snapshot.control("button.primary")
    assert button.color("hover_border") == "#010203"
    assert button.color("pressed_foreground") == "#040506"


@pytest.mark.parametrize("size,height", (("sm", 30), ("md", 44), ("lg", 58)))
def test_button_height_is_per_variant(qapp, qtbot, size, height):
    _install(qapp, {"button": {"outline": {f"height_{size}": height}}})
    button = Button("Save", variant="outline", size=size)
    qtbot.addWidget(button)
    assert button.minimumHeight() == height


def test_changing_variant_applies_that_variants_height(qapp, qtbot):
    _install(qapp, {"button": {"outline": {"height_md": 52}}})
    button = Button("Save")
    qtbot.addWidget(button)
    assert button.minimumHeight() != 52
    button.set_variant("outline")
    assert button.minimumHeight() == 52


def test_button_metric_overrides_reach_the_stylesheet(qapp):
    _install(qapp, {"button": {"ghost": {"font_weight": 800, "padding_md": 31}}})
    sheet = qapp.styleSheet()
    assert "font-weight: 800" in sheet
    assert "padding: 0px 31px" in sheet


def test_input_tokens(qapp, qtbot):
    fields = {"height_md": 51, "error": "#AB0102", "placeholder": "#0A0B0C", "padding": 17}
    manager = _install(qapp, {"input": fields})
    field = TextInput(placeholder="Name")
    qtbot.addWidget(field)
    assert field.minimumHeight() == 51
    assert field.palette().placeholderText().color().name().upper() == "#0A0B0C"
    assert manager.snapshot.control("input").color("error") == "#AB0102"
    assert "padding: 0px 17px" in qapp.styleSheet()


def test_card_tokens_and_gradient(qapp, qtbot):
    manager = _install(qapp, {"card": {"background": "@extra.glow", "gap": 23, "body_gap": 19}},
                       extra={"glow": ["#AACCEE", "#335577"]})
    card = Card(header="Storage")
    qtbot.addWidget(card)
    assert card.layout().spacing() == 23
    assert card.body_layout().spacing() == 19
    assert manager.snapshot.control("card").fills["background"] == ("#AACCEE", "#335577")


@pytest.mark.parametrize("components,path", (
    ({"button": {"primary": {"font_weight": 1200}}}, "$.components.button.primary.font_weight"),
    ({"button": {"primary": {"sparkle": "#FFFFFF"}}}, "$.components.button.primary.sparkle"),
    ({"input": {"height_md": "tall"}}, "$.components.input.height_md"),
    ({"card": {"gap": -1}}, "$.components.card.gap"),
))
def test_invalid_fields_are_rejected_with_their_path(qapp, components, path):
    with pytest.raises(ThemeError) as error:
        _install(qapp, components)
    assert error.value.path == path
