from pathlib import Path

import pytest
from PySide6.QtCore import QEvent, Qt
from PySide6.QtWidgets import QApplication, QPushButton, QWidget

from vgforma_ui import PRESETS, NavigationView, ThemeError, ThemeManager, Tooltip
from vgforma_ui.theme.schema import parse_document

_SAMPLE = Path(__file__).parents[2] / "docs" / "examples" / "navigation-help.json"


@pytest.mark.parametrize("preset", PRESETS)
@pytest.mark.parametrize("mode", ("light", "dark"))
def test_navigation_and_tooltip_keep_their_defaults(qapp, preset, mode):
    manager = ThemeManager.install(qapp, preset=preset, mode=mode)
    theme = manager.snapshot
    navigation = theme.control("navigation_view")
    tooltip = theme.control("tooltip")
    subtle = theme.control_style == "subtle"
    assert navigation.metric("sidebar_width") == theme.font_size() * 14
    assert navigation.metric("compact_width") == theme.control_height("lg") + theme.space(3)
    assert navigation.color("selected_indicator") == theme.color("accent" if subtle else "control_border")
    assert navigation.metric("route_radius") == theme.radius("sm" if subtle else "md")
    assert tooltip.metric("delay") == 550
    assert tooltip.color("background") == theme.color("elevated")


def test_navigation_theme_changes_keep_state_and_own_their_spacing(qapp, qtbot):
    manager = ThemeManager.install(qapp, preset="mist")
    nav = NavigationView(title="Library")
    qtbot.addWidget(nav)
    first, second = QWidget(), QWidget()
    nav.add_page("recent", "Recent", first, icon="folder")
    nav.add_page("all", "All folders", second, icon="list", footer=True)
    nav.navigate("all")
    with qtbot.assertNotEmitted(nav.route_changed), qtbot.assertNotEmitted(nav.compact_changed):
        manager.load_theme(parse_document(_SAMPLE.read_bytes()))
    assert nav.stack.currentWidget() is second and nav.current_route() == "all"
    assert nav._sidebar.width() == 224 and nav._body.box().spacing() == 18
    assert nav._links.box().spacing() == 5
    link = nav._group.checkedButton()
    assert link.accessibleName() == "All folders" and link.minimumHeight() == 34
    nav.set_compact(True)
    with qtbot.assertNotEmitted(nav.route_changed), qtbot.assertNotEmitted(nav.compact_changed):
        manager.set_mode("dark")
    assert nav.current_route() == "all" and nav._sidebar.width() == 58
    assert nav._group.checkedButton() is link
    nav.set_compact(False)
    assert nav._sidebar.width() == 224 and nav._group.checkedButton() is link


def test_tooltip_delay_and_width_follow_theme_and_keep_screen_bounds(qapp, qtbot):
    document = parse_document(_SAMPLE.read_bytes())
    manager = ThemeManager.install(qapp, theme=document, mode="light")
    owner = QPushButton("Open")
    qtbot.addWidget(owner)
    owner.move(200, 180)
    owner.show()
    tooltip = Tooltip(owner, "Open the selected item or use the keyboard shortcut. " * 4)
    QApplication.sendEvent(owner, QEvent(QEvent.Type.Enter))
    assert tooltip._timer.interval() == 300
    document["components"]["tooltip"]["delay"] = 10
    manager.load_theme(document)
    assert tooltip._timer.interval() == 300
    qtbot.waitUntil(tooltip.is_visible)
    assert tooltip._bubble.width() == 240
    assert owner.screen().availableGeometry().contains(tooltip._bubble.geometry())
    qtbot.keyClick(owner, Qt.Key.Key_Escape)
    assert not tooltip.is_visible()
    QApplication.sendEvent(owner, QEvent(QEvent.Type.Enter))
    assert tooltip._timer.interval() == 10


def test_explicit_tooltip_delay_overrides_theme(qapp, qtbot):
    ThemeManager.install(qapp, theme=parse_document(_SAMPLE.read_bytes()))
    owner = QPushButton("Help")
    qtbot.addWidget(owner)
    owner.show()
    tooltip = Tooltip(owner, "Keyboard help", delay=75)
    QApplication.sendEvent(owner, QEvent(QEvent.Type.Enter))
    assert tooltip._timer.interval() == 75


@pytest.mark.parametrize(("kind", "field", "value"), [
    ("tooltip", "maximum_width", 0),
    ("tooltip", "background", "@extra.missing"),
    ("navigation_view", "compact_width", 513),
    ("navigation_view", "route_height", True),
])
def test_invalid_navigation_and_tooltip_tokens_are_atomic(qapp, kind, field, value):
    manager = ThemeManager.install(qapp)
    snapshot = manager.snapshot
    with pytest.raises(ThemeError) as error:
        manager.load_theme({
            "schema_version": 2, "id": "invalid-nav", "extends": "mist",
            "components": {kind: {field: value}},
        })
    assert error.value.path == f"$.components.{kind}.{field}"
    assert manager.snapshot is snapshot
