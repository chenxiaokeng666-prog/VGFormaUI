"""Tests for the P2/P3 completion batch."""
from __future__ import annotations

from PySide6.QtCore import QEasingCurve, Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QGraphicsDropShadowEffect, QLabel, QWidget

from vgforma_ui import (
    Card,
    LazyListModel,
    Menu,
    NavigationRail,
    NavigationView,
    ProgressBar,
    ResponsiveContainer,
    SequenceProvider,
    Text,
    ThemeManager,
    ThemeScope,
    Tooltip,
    TrayHelper,
    send_native_notification,
    set_window_backdrop,
)
from vgforma_ui.styles.registry import recipe_sheet
from vgforma_ui.theme.extensions import validate_extensions


def test_type_ramp_tokens_and_text_tabular_line_height(qapp, qtbot):
    ThemeManager.install(qapp, preset="minimal", mode="light")
    validate_extensions({
        "typography": {
            "tabular_numbers": True,
            "line_heights": {"body": 160, "heading": 130},
        },
    })
    label = Text("12345", variant="body", rich=True, tabular=True, line_height=160)
    qtbot.addWidget(label)
    assert label.tabular() is True
    assert label.line_height() == 160
    assert "line-height: 160%" in label.styleSheet()
    label.set_tabular(False)
    label.set_line_height(140)
    assert label.tabular() is False
    assert label.line_height() == 140
    assert "line-height: 140%" in label.styleSheet()


def test_card_raised_elevation_and_tooltip_title_shortcut_fade(qapp, qtbot):
    tm = ThemeManager.install(qapp, preset="minimal", mode="light")
    tm.set_reduced_motion(True)
    host = QWidget()
    qtbot.addWidget(host)
    card = Card(Text("Elevated"), elevation="raised", parent=host)
    assert isinstance(card.graphicsEffect(), QGraphicsDropShadowEffect)
    host.resize(300, 120)
    host.show()
    card.grab()

    btn = QLabel("Hover", host)
    btn.show()
    qapp.processEvents()
    tip = Tooltip(btn, "Save file", title="Save", shortcut="Ctrl+S", delay=0)
    tip._show()
    assert tip.is_visible()
    assert "<b>Save</b>" in tip._bubble.text()
    assert "Ctrl+S" in tip._bubble.text()
    assert isinstance(tip._bubble.graphicsEffect(), QGraphicsDropShadowEffect)
    tip.dismiss()
    assert not tip.is_visible()


def test_navigation_rail_edge_to_edge_and_nav_view_transitions(qapp, qtbot):
    tm = ThemeManager.install(qapp, preset="minimal", mode="light")
    tm.set_reduced_motion(False)
    rail = NavigationRail(label="Apps", edge_to_edge=True)
    qtbot.addWidget(rail)
    rail.add_item("home", "Home", icon="home")
    assert rail.edge_to_edge() is True
    assert rail._buttons["home"].width() == rail.width()
    rail.set_edge_to_edge(False)
    assert rail.edge_to_edge() is False
    assert rail._buttons["home"].width() < rail.width()

    nav = NavigationView(title="App")
    qtbot.addWidget(nav)
    nav.add_page("a", "A", Text("Page A"), icon="home")
    nav.add_page("b", "B", Text("Page B"), icon="settings")
    nav.resize(600, 400)
    nav.show()
    assert nav.page_transition() is True
    nav.navigate("b")
    assert nav.current_route() == "b"
    nav.set_compact(True)
    assert nav.is_compact() is True
    nav.set_page_transition(False)
    assert nav.page_transition() is False


def test_recipes_builtin_kinds_and_easing_tokens(qapp, qtbot):
    from vgforma_ui.theme.schema import load_preset

    tm = ThemeManager.install(qapp, preset="minimal", mode="light")
    doc = load_preset("minimal")
    doc["schema_version"] = 2
    doc["easing"] = "InOutCubic"
    tm._commit(document=doc)
    snap = tm.snapshot
    sheet = recipe_sheet(
        snap,
        {
            "button": lambda s: {"font-weight": 700, "min-height": 40, "color": s.color("text")},
            "custom_tag": lambda s: {"background-color": s.color("accent"), "border-radius": 8},
        },
    )
    assert 'QWidget[vgf="button"]' in sheet
    assert "font-weight: 700" in sheet
    assert "min-height: 40px" in sheet
    assert 'QWidget[vgf="app-custom_tag"]' in sheet

    bar = ProgressBar()
    qtbot.addWidget(bar)
    assert bar._fill.easingCurve().type() == QEasingCurve.Type.InOutCubic


def test_theme_scope_per_window(qapp, qtbot):
    ThemeManager.install(qapp, preset="minimal", mode="light")
    win1 = QWidget()
    win2 = QWidget()
    qtbot.addWidget(win1)
    qtbot.addWidget(win2)
    scope1 = ThemeScope(win1, preset="minimal", mode="light")
    scope2 = ThemeScope(win2, preset="minimal", mode="dark", accent="violet")
    seen = []
    scope2.theme_changed.connect(seen.append)
    assert scope1.snapshot.mode == "light"
    assert scope2.snapshot.mode == "dark"
    scope2.set_mode("light")
    assert scope2.snapshot.mode == "light"
    assert len(seen) == 1


def test_responsive_container_respects_app_hidden(qapp, qtbot):
    container = ResponsiveContainer()
    qtbot.addWidget(container)
    always = QLabel("Always")
    wide_only = QLabel("Wide")
    app_hidden = QLabel("Secret")
    app_hidden.hide()
    container.add_widget(always, min_breakpoint="xs", max_breakpoint="xl")
    container.add_widget(wide_only, min_breakpoint="lg", max_breakpoint="xl")
    container.add_widget(app_hidden, min_breakpoint="xs", max_breakpoint="xl")
    container.show()

    container.resize(400, 100)
    qapp.processEvents()
    assert container.current_breakpoint() == "xs"
    assert wide_only.isHidden()
    assert app_hidden.isHidden()

    container.resize(1100, 100)
    qapp.processEvents()
    assert container.current_breakpoint() == "lg"
    assert not wide_only.isHidden()
    assert app_hidden.isHidden()

    container.set_app_visible(always, False)
    assert always.isHidden()


def test_lazy_list_model_row_eviction(qapp):
    from vgforma_ui import ListItem

    provider = SequenceProvider([ListItem(id=str(i), title=f"Row {i}") for i in range(100)])
    model = LazyListModel(provider, page_size=30, max_cached_rows=50)
    evicted = []
    model.rows_evicted.connect(evicted.append)
    while model.canFetchMore():
        model.fetchMore()
    assert model.rowCount() == 50
    assert model.evicted_count() == 50
    assert sum(evicted) == 50
    assert model.data(model.index(0, 0), Qt.ItemDataRole.DisplayRole) == "Row 50"


def test_icon_density_scaling(qapp):
    tm = ThemeManager.install(qapp, preset="minimal", mode="light")
    normal_size = tm.snapshot.control("icon").metric("size")
    tm.set_density("compact")
    compact_size = tm.snapshot.control("icon").metric("size")
    compact_stroke = tm.snapshot.control("icon").metric("stroke_width")
    tm.set_density("comfortable")
    comfortable_size = tm.snapshot.control("icon").metric("size")
    assert compact_size < normal_size < comfortable_size
    assert compact_stroke == 1


def test_windows_integration_helpers(qapp, qtbot):
    ThemeManager.install(qapp, preset="minimal", mode="light")
    win = QWidget()
    qtbot.addWidget(win)
    # Must return bool without raising on any Windows build or offscreen platform.
    assert isinstance(set_window_backdrop(win, "mica"), bool)
    assert isinstance(send_native_notification("Title", "Body"), bool)

    pm = QPixmap(16, 16)
    pm.fill(Qt.GlobalColor.blue)
    tray = TrayHelper(QIcon(pm), "VGForma")
    menu = Menu("Tray")
    menu.add_item("Quit")
    tray.set_menu(menu)
    flyout = QLabel("Tray Flyout")
    qtbot.addWidget(flyout)
    tray.set_flyout(flyout)
    tray.show_flyout()
    assert flyout.isVisible()
    flyout.hide()
