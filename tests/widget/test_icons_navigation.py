import pytest
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QAccessible, QAction, QIcon
from PySide6.QtWidgets import QLineEdit, QToolButton, QWidget

from vgforma_ui import ICONS, Icon, IconButton, NavigationView, ThemeManager, themed_icon


@pytest.mark.parametrize("scale", [1.0, 1.5, 2.0])
def test_vector_icons_render_at_device_scale(qapp, scale):
    for name in ICONS:
        pixmap = themed_icon(name).pixmap(QSize(16, 16), scale)
        assert pixmap.devicePixelRatio() == scale
        assert pixmap.width() == 16 * scale
        assert not pixmap.mask().isNull()
        assert any(pixmap.toImage().pixelColor(x, y).alpha()
                   for x in range(pixmap.width()) for y in range(pixmap.height()))


def test_icon_roles_and_direction(qapp, qtbot):
    theme = ThemeManager.install(qapp, mode="light")
    icon = themed_icon("add", role="accent")
    before = icon.pixmap(20).toImage()
    theme.set_mode("dark")
    assert before != icon.pixmap(20).toImage()
    assert icon.pixmap(20, QIcon.Mode.Disabled).toImage() != icon.pixmap(20).toImage()
    label = Icon("back", accessible_name="Back")
    qtbot.addWidget(label)
    left = label.grab().toImage()
    label.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    assert label.grab().toImage() != left
    with pytest.raises(ValueError):
        themed_icon("unknown")
    with pytest.raises(ValueError):
        IconButton("add", " ")


def test_icon_button_shares_one_action(qapp, qtbot):
    manager = ThemeManager.install(qapp)
    action = QAction(themed_icon("grid"), "Grid", qapp)
    action.setCheckable(True)
    button = IconButton(action, "Grid view")
    qtbot.addWidget(button)
    button.show()
    assert QAccessible.queryAccessibleInterface(button).text(QAccessible.Text.Name) == "Grid view"
    triggered = []
    action.triggered[bool].connect(triggered.append)
    qtbot.keyClick(button, Qt.Key.Key_Space)
    assert triggered == [True] and button.isChecked()
    action.setEnabled(False)
    button.click()
    assert triggered == [True]
    local = IconButton("save", "Save")
    qtbot.addWidget(local)
    local.setDisabled(True)
    manager.set_mode("dark")
    assert not button.isEnabled() and not local.isEnabled()
    action.deleteLater()


def test_navigation_keeps_pages_and_footer(qapp, qtbot):
    manager = ThemeManager.install(qapp, preset="mist")
    nav = NavigationView(title="Library")
    qtbot.addWidget(nav)
    nav.add_section("Main")
    field = QLineEdit("keep this")
    nav.add_page("home", "Home", field, icon="home")
    second = QWidget()
    nav.add_page("settings", "Settings", second, icon="sliders", footer=True)
    with pytest.raises(ValueError):
        nav.add_page("home", "Duplicate", second, icon="grid")
    with pytest.raises(KeyError):
        nav.navigate("missing")
    nav.resize(640, 480)
    nav.show()
    qapp.processEvents()
    seen = []
    nav.route_changed.connect(seen.append)
    assert nav.current_route() == "home"
    qtbot.keyClick(nav.toggle, Qt.Key.Key_Space)
    assert nav.is_compact()
    footer = next(b for b in nav.findChildren(QToolButton) if b.accessibleName() == "Settings")
    assert footer.isVisible() and footer.toolButtonStyle() == Qt.ToolButtonStyle.ToolButtonIconOnly
    qtbot.keyClick(footer, Qt.Key.Key_Space)
    assert nav.stack.currentWidget() is second and footer.isChecked()
    manager.set_mode("dark")
    nav.set_compact(False)
    nav.navigate("home")
    nav.navigate("home")
    assert seen == ["settings", "home"]
    assert nav.stack.currentWidget() is field and field.text() == "keep this"
    assert footer.toolButtonStyle() == Qt.ToolButtonStyle.ToolButtonTextBesideIcon


def test_icon_drawings_are_parsed_once(qapp):
    from vgforma_ui.components.icons import _renderer

    ThemeManager.install(qapp)
    icon = themed_icon("folder")
    first = icon.pixmap(20).toImage()
    before = _renderer.cache_info()
    assert icon.pixmap(20).toImage() == first
    icon.pixmap(48)
    after = _renderer.cache_info()
    assert after.misses == before.misses and after.hits > before.hits


def _route_nav(qapp, qtbot):
    nav = NavigationView(title="Library")
    qtbot.addWidget(nav)
    nav.add_page("home", "Home", QWidget(), icon="home")
    nav.add_page("search", "Search", QWidget(), icon="search")
    nav.resize(640, 480)
    nav.show()
    qapp.processEvents()
    routes = {b.accessibleName(): b for b in nav.findChildren(QToolButton) if b.property("vgf") == "route"}
    return nav, routes


def test_route_text_is_the_label_and_gap_is_a_token(qapp, qtbot):
    manager = ThemeManager.install(qapp, preset="mist")
    _, routes = _route_nav(qapp, qtbot)
    assert routes["Home"].text() == "Home"
    before = routes["Home"].sizeHint().width()
    manager.load_theme({"schema_version": 2, "id": "gap", "extends": "mist",
                        "components": {"navigation_view": {"route_icon_gap": 40}}})
    gap = manager.snapshot.control("navigation_view").metric("route_icon_gap")
    assert gap == 40 and routes["Home"].sizeHint().width() > before


def test_route_marker_animates_to_the_selected_route(qapp, qtbot):
    ThemeManager.install(qapp, preset="mist")
    nav, routes = _route_nav(qapp, qtbot)
    nav.navigate("search")
    assert routes["Home"]._marker == 0
    assert routes["Search"]._marker < 1
    qtbot.waitUntil(lambda: routes["Search"]._marker == 1)


def test_route_marker_is_immediate_with_reduced_motion(qapp, qtbot):
    manager = ThemeManager.install(qapp, preset="mist")
    manager.set_reduced_motion(True)
    nav, routes = _route_nav(qapp, qtbot)
    nav.navigate("search")
    assert routes["Search"]._marker == 1


def test_gallery_shared_shortcut(qapp, qtbot):
    from vgforma_ui.gallery.app import GalleryWindow

    theme = ThemeManager.install(qapp, preset="mist", mode="light")
    window = GalleryWindow(theme)
    qtbot.addWidget(window)
    window.show()
    window.navigation.navigate("icons")
    window.activateWindow()
    qapp.processEvents()
    button = next(b for b in window.findChildren(IconButton) if b.accessibleName() == "Icons only")
    qtbot.keyClick(window, Qt.Key.Key_G, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    assert button.isChecked()
    theme.set_mode("dark")
    assert button.isChecked()
    button.click()
    assert not button.isChecked()


def test_icon_button_status_dot_and_label(qapp, qtbot):
    ThemeManager.install(qapp)
    button = IconButton("bell", "Alerts")
    qtbot.addWidget(button)
    button.show()
    before = button.grab().toImage()

    with pytest.raises(ValueError, match="label"):
        button.set_status("   ")
    button.set_status("3 unread alerts", tone="danger")
    assert button.status() == ("3 unread alerts", "danger")
    assert button.accessibleDescription() == "3 unread alerts"
    assert button.grab().toImage() != before

    button.set_status(None)
    assert button.status() is None
    assert button.accessibleDescription() == ""
