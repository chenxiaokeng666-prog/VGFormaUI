import pytest
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QLabel, QStyleOptionViewItem

from vgforma_ui import (
    Button,
    ButtonAppearance,
    IconButton,
    ListItem,
    SequenceProvider,
    Switch,
    TextInput,
    ThemeError,
    ThemeManager,
    VirtualList,
    themed_icon,
)
from vgforma_ui.theme.manager import BEGIN


def brand():
    return {
        "schema_version": 2, "id": "brand", "extends": "mist",
        "extra": {"brand": "#4059AA", "chart": ["@accent", "#008877"]},
        "components": {
            "button": {
                "primary": {"background": "@extra.brand", "radius": 10},
                "success": {"background": "#007347", "foreground": "#FFFFFF"},
            },
            "input": {"background": "#E7F4FF"},
            "card": {"radius": 12},
        },
        "typography": {"family": "Segoe UI", "button_weight": 500},
    }


def pixel(widget):
    widget.resize(180, 48)
    image = widget.grab().toImage()
    return image.pixelColor(image.width() // 2, image.height() // 2).name()


def test_override_inheritance_and_switching(qapp, qtbot):
    doc = brand()
    manager = ThemeManager.install(qapp, theme=doc, mode="light")
    t = manager.snapshot
    assert t.color("accent") == "#365F8E" and t.control_style == "subtle"
    assert t.extra["chart"] == ("#365F8E", "#008877")
    assert t.components["button.primary"]["background"] == "#4059AA"
    with pytest.raises(TypeError):
        t.components["button.primary"]["radius"] = 4
    primary = Button("")
    success = Button("", variant="success")
    field = TextInput()
    for w in (primary, success, field):
        qtbot.addWidget(w)
    assert pixel(primary) == "#4059aa"
    assert pixel(success) == "#007347"
    assert pixel(field) == "#e7f4ff"
    doc["extra"]["brand"] = "#000000"
    manager.set_mode("dark")
    assert pixel(primary) == "#4059aa"
    assert manager.snapshot.extra["chart"][0] == manager.snapshot.color("accent")
    manager.set_preset("minimal")
    assert success.property("variant") == "secondary"
    manager.load_theme(brand())
    assert success.property("variant") == "success" and pixel(success) == "#007347"


@pytest.mark.parametrize(("field", "bad", "path"), [
    ("extra", {"c": ["@accent"]}, "$.extra.c"),
    ("components", {"button": {"success": {"background": "@extra.absent"}}},
     "$.components.button.success.background"),
    ("components", {"card": {"border": "@extra.chart"}}, "$.components.card.border"),
    ("components", {"button": {"test": {"radius": True}}}, "$.components.button.test.radius"),
    ("typography", {"family": 'Bad"; } QWidget {'}, "$.typography.family"),
    ("density", "smallest", "$.density"),
])
def test_invalid_changes_atomic(qapp, field, bad, path):
    manager = ThemeManager.install(qapp)
    original = manager.snapshot
    sheet = qapp.styleSheet()
    with pytest.raises(ThemeError) as exc:
        manager.load_theme({**brand(), field: bad})
    assert exc.value.path == path
    assert manager.snapshot is original and qapp.styleSheet() == sheet


def test_density_layout_and_tone(qapp, qtbot):
    manager = ThemeManager.install(qapp, theme=brand())
    control = Button("Approve", variant="soft", tone="success", shape="pill")
    field = TextInput("keep")
    switch = Switch("On", checked=True)
    view = VirtualList(SequenceProvider([ListItem(1, "A", "B")]))
    for w in (control, field, switch, view):
        qtbot.addWidget(w)
    view.list_model().fetchMore()

    def dimensions():
        hint = view.itemDelegate().sizeHint(QStyleOptionViewItem(), view.model().index(0, 0))
        return control.minimumHeight(), field.minimumHeight(), manager.snapshot.space(4), hint.height()

    normal = dimensions()
    manager.set_density("compact")
    assert all(a < b for a, b in zip(dimensions(), normal, strict=True))
    assert field.text() == "keep" and switch.isChecked()
    manager.set_density(None)
    assert dimensions() == normal
    local = Button("Save", appearance=ButtonAppearance(radius=9, font_weight=700))
    qtbot.addWidget(local)
    assert "9px" in local.styleSheet() and not control.styleSheet()
    with pytest.raises(ValueError):
        Button("Bad", appearance=ButtonAppearance(radius=-1))
    manager.set_density("comfortable")
    assert "9px" in local.styleSheet()


def test_host_priority_and_scoped_recipe(qapp, qtbot):
    host = 'QPushButton[vgf="button"][variant="primary"] { background-color: #137759; }'
    qapp.setStyleSheet(host)
    manager = ThemeManager.install(qapp, mode="light", host_overrides=True)
    button = Button("")
    qtbot.addWidget(button)
    assert pixel(button) == "#137759"
    manager.register_recipe("chip", lambda t: {"color": t.color("accent"), "padding": t.space(2)})
    chip = QLabel("Chip")
    plain = QLabel("Plain")
    chip.setProperty("vgf", "app-chip")
    for w in (chip, plain):
        qtbot.addWidget(w)
        w.ensurePolished()
    assert chip.palette().windowText().color() != plain.palette().windowText().color()
    original = manager.snapshot
    with pytest.raises(ThemeError):
        manager.register_recipe("chip", lambda t: {"color": "#fff; } QWidget {"}, replace=True)
    assert manager.snapshot is original
    manager.set_mode("dark")
    assert chip.palette().windowText().color().name() == manager.snapshot.color("accent").lower()
    manager.reapply_stylesheet()
    assert qapp.styleSheet().endswith(host) and qapp.styleSheet().count(BEGIN) == 1
    manager.unregister_recipe("chip")
    assert "app-chip" not in qapp.styleSheet()
    manager.uninstall()
    assert qapp.styleSheet() == host


def test_namespaced_icons_and_input_slots(qapp, qtbot):
    manager = ThemeManager.install(qapp)
    manager.register_icon_set("brand", {"mark": "M3 3L21 21M3 21L21 3"})
    icon = themed_icon("brand:mark")
    button = IconButton("brand:mark", "Brand")
    qtbot.addWidget(button)
    action = QAction(icon, "Clear", button)
    field = TextInput("Test", prefix=icon, suffix=action)
    qtbot.addWidget(field)
    action.triggered.connect(field.clear)
    assert len(field.actions()) == 2 and action in field.actions()
    action.trigger()
    assert not field.text()
    with pytest.raises(ValueError):
        manager.register_icon_set("brand", {"x": '<svg onload="x">'})
    manager.uninstall()
    with pytest.raises(ValueError):
        themed_icon("brand:mark")
    assert not icon.pixmap(20).isNull()


def test_translated_gallery_preserves_keys_and_actions(qapp, qtbot):
    from PySide6.QtCore import QTranslator

    from vgforma_ui import SettingsCard, SettingsRow
    from vgforma_ui.gallery.app import GalleryWindow

    class Pseudo(QTranslator):
        def isEmpty(self):
            return False

        def translate(self, context, source, disambiguation=None, n=-1):
            return f"[{source}]" if context == "VGFormaGallery" else source

    translator = Pseudo()
    qapp.installTranslator(translator)
    try:
        manager = ThemeManager.install(qapp, mode="light", preset="mist")
        window = GalleryWindow(manager)
        qtbot.addWidget(window)
        window.show()
        window.navigation.navigate("customize")
        assert window.windowTitle().startswith("[")
        assert window._density.currentText() == "[Normal]"
        window._density.setCurrentIndex(0)
        assert manager.snapshot.density == "compact"
        assert window._preset.currentText() == "[Mist]"
        assert window.findChild(SettingsCard).control is window._density
        assert any(isinstance(row.control, Switch) for row in window.findChildren(SettingsRow))
        manager.set_mode("dark")
        assert window._mode.currentText() == "[Dark]"
        window.grab()
    finally:
        qapp.removeTranslator(translator)


def test_raised_gradient_and_motion(qapp, qtbot):
    from PySide6.QtCore import QEasingCurve

    from vgforma_ui import Card

    doc = brand()
    doc["components"]["card"]["raised"] = "@extra.chart"
    doc["easing"] = "Linear"
    manager = ThemeManager.install(qapp, theme=doc)
    switch = Switch("Animate")
    card = Card(elevation="raised")
    qtbot.addWidget(switch)
    qtbot.addWidget(card)
    card.resize(220, 80)
    image = card.grab().toImage()
    assert image.pixelColor(25, 40) != image.pixelColor(190, 40)
    assert switch._slide.easingCurve().type() == QEasingCurve.Type.Linear
    manager.set_preset("minimal")
    assert switch._slide.easingCurve().type() == QEasingCurve.Type.OutCubic


def test_recipe_failure_on_theme_switch_keeps_previous_snapshot(qapp):
    manager = ThemeManager.install(qapp, mode="light")
    manager.register_recipe("custom", lambda t: {"color": "bad" if t.is_dark else t.color("accent")})
    before = manager.snapshot
    with pytest.raises(ThemeError):
        manager.set_mode("dark")
    assert manager.snapshot is before and manager.mode_setting == "light"
    manager.unregister_recipe("custom")
    manager.set_mode("dark")
    assert manager.snapshot.is_dark


def test_v1_strict_and_v2_inheritance():
    from vgforma_ui.theme.schema import load_preset, resolve_all, validate_document

    with pytest.raises(ThemeError):
        validate_document({"schema_version": 1, "id": "old", "extends": "mist", "extra": {}})
    parent = brand()
    child = {"schema_version": 2, "id": "child", "extends": "brand", "extra": {"brand": "#112233"}}
    _, _, style, options = resolve_all(child, "dark", loader=lambda key: parent if key == "brand" else load_preset(key))
    assert style == "subtle" and options["components"]["button.primary"]["background"] == "#112233"
    assert parent["components"]["button"]["primary"]["background"] == "@extra.brand"
