"""Every component takes style= and look=. The mapping is checked as a table, then on real widgets."""
import inspect

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMainWindow, QWidget

import vgforma_ui as ui
from vgforma_ui.components import _style
from vgforma_ui.components._styleable import SPECS, tokens
from vgforma_ui.theme.controls import CONTROL_COLORS, CONTROL_METRICS
from vgforma_ui.theme.manager import current_theme

RED, BLUE, DARK = "#d01234", "#1234d0", "#101020"

# Public widgets without style= of their own, and why. A new widget must either be styleable or be added here.
EXEMPT = {
    "Column": "layout: draws nothing",
    "AutoSuggestBox": "subclass of styled TextInput",
    "BreadcrumbBar": "composition of Button crumbs, Icon chevrons and Text",
    "Calendar": "themed QCalendarWidget wrapper",
    "ColorPicker": "composition of styled Button swatch and TextInput",
    "CommandBar": "composition of Button commands, Separator and Menu overflow",
    "CommandPalette": "QDialog popup of TextInput and command list",
    "CompareViewer": "composition of styled ImageViewers and standard controls",
    "DataGrid": "QTableView with themed scrollbars and sortable proxy",
    "DatePicker": "composition of Button and PopupSurface Calendar",
    "Drawer": "overlay scrim with styled Card side sheet",
    "Expander": "general wrapper subclass of styled SettingsExpander",
    "FilePicker": "convenience subclass of styled PathInput",
    "FilterBar": "composition of FlowLayout, Button chips and LinkButton",
    "Flyout": "anchored popup subclass of PopupSurface",
    "FolderPicker": "convenience subclass of styled PathInput",
    "Grid": "2D QGridLayout container",
    "Pagination": "composition of IconButton and Button page numbers",
    "PropertyGrid": "QFormLayout of styled Switch, NumberBox, ComboBox and TextInput",
    "ResponsiveContainer": "layout: draws nothing",
    "Sparkline": "lightweight painted trend line using theme tone",
    "SplitPane": "QSplitter with themed handle painting",
    "StatCard": "Card subclass composing Title, Value, Badge and Sparkline",
    "Stepper": "composition of Badge steps, Separator lines and Text",
    "TabView": "composition of QTabBar, IconButton, Separator and QStackedWidget",
    "TagInput": "FlowLayout of styled Button chips and TextInput",
    "TeachingTip": "anchored callout subclass of PopupSurface",
    "TimePicker": "composition of styled ComboBox selectors",
    "TreeView": "QTreeView with themed scrollbars and lazy node loading",
    "Row": "layout: draws nothing",
    "Page": "layout: draws nothing",
    "Spacer": "layout: draws nothing",
    "Gap": "layout: draws nothing",
    "FormField": "layout of a Text and a control, which are styled themselves",
    "SettingsRow": "drawn by its SettingsSection, which is styled",
    "StatusItem": "drawn by its StatusBar, which is styled",
}


@pytest.fixture
def manager(qapp):
    theme = ui.ThemeManager.install(qapp, preset="mist", mode="light")
    theme.set_reduced_motion(True)
    return theme


@pytest.fixture
def host(manager, qtbot):
    widget = QWidget()
    qtbot.addWidget(widget)
    widget.resize(700, 600)
    widget.show()
    return widget


def test_every_public_widget_is_styleable_or_exempt():
    missing = []
    for name in ui.__all__:
        value = getattr(ui, name)
        if inspect.isclass(value) and issubclass(value, QWidget) and name not in EXEMPT:
            if not hasattr(value, "set_style_overrides"):
                missing.append(name)
    assert not missing, f"Add @styleable and a Spec, or an EXEMPT entry with the reason: {missing}"


@pytest.mark.parametrize("name", sorted(SPECS))
def test_every_key_points_at_tokens_that_exist(name):
    spec = SPECS[name]
    colors, metrics = set(CONTROL_COLORS[spec.kind]), set(CONTROL_METRICS[spec.kind])
    for fields in (spec.colors, *spec.states.values()):
        for key, names in fields.items():
            assert key in _style._COLORS
            assert set(names) <= colors, (name, key, set(names) - colors)
    for key, names in spec.sizes.items():
        assert key in _style._SIZES
        assert set(names) <= metrics, (name, key, set(names) - metrics)
    for key, derived in spec.derive.items():
        assert key in spec.colors
        assert set(derived) <= colors, (name, key, set(derived) - colors)


_hosts: list[QWidget] = []


def _host(kind=QWidget):
    _hosts.append(kind())
    return _hosts[-1]


FACTORIES = {
    "AccentPicker": lambda **k: ui.AccentPicker(**k),
    "Badge": lambda **k: ui.Badge("New", **k),
    "Checkbox": lambda **k: ui.Checkbox("Remember", **k),
    "ComboBox": lambda **k: ui.ComboBox("Folder", **k),
    "ConfirmDialog": lambda **k: ui.ConfirmDialog("Delete?", confirm_text="Delete", **k),
    "ContentDialog": lambda **k: ui.ContentDialog("Title", message="Message", **k),
    "DropZone": lambda **k: ui.DropZone("Drop files here", **k),
    "EmptyState": lambda **k: ui.EmptyState("Nothing here", icon="search", **k),
    "Icon": lambda **k: ui.Icon("search", **k),
    "IconButton": lambda **k: ui.IconButton("search", "Search", **k),
    "InfoBar": lambda **k: ui.InfoBar("Saved", **k),
    "LinkButton": lambda **k: ui.LinkButton("Read more", **k),
    "LoadingOverlay": lambda **k: ui.LoadingOverlay(QWidget(), **k),
    "Menu": lambda **k: ui.Menu(**k),
    "NavigationView": lambda **k: ui.NavigationView(title="App", **k),
    "NumberBox": lambda **k: ui.NumberBox(**k),
    "PathInput": lambda **k: ui.PathInput(**k),
    "ProgressBar": lambda **k: ui.ProgressBar(**k),
    "RadioGroup": lambda **k: ui.RadioGroup("Size", [("s", "Small"), ("l", "Large")], **k),
    "SearchBox": lambda **k: ui.SearchBox("Search", **k),
    "SegmentedControl": lambda **k: ui.SegmentedControl("View", **k),
    "Separator": lambda **k: ui.Separator(**k),
    "Skeleton": lambda **k: ui.Skeleton(**k),
    "SettingsExpander": lambda **k: ui.SettingsExpander("Advanced", QWidget(), **k),
    "SettingsSection": lambda **k: ui.SettingsSection(title="General", **k),
    "Slider": lambda **k: ui.Slider("Volume", **k),
    "StatusBar": lambda **k: ui.StatusBar(**k),
    "Switch": lambda **k: ui.Switch("Dark mode", **k),
    "Text": lambda **k: ui.Text("Hello", **k),
    "PasswordInput": lambda **k: ui.PasswordInput(**k),
    "TextArea": lambda **k: ui.TextArea(**k),
    "ScrollArea": lambda **k: ui.ScrollArea(**k),
    "HeroSurface": lambda **k: ui.HeroSurface(**k),
    "Avatar": lambda **k: ui.Avatar("Alex Morgan", **k),
    "NavigationRail": lambda **k: ui.NavigationRail(label="Apps", **k),
    "UserCard": lambda **k: ui.UserCard("Alex Morgan", **k),
    "TextInput": lambda **k: ui.TextInput(**k),
    "TitleBar": lambda **k: ui.TitleBar(_host(QMainWindow), custom=False, **k),
    "Toast": lambda **k: ui.Toast("Saved", _host(), "", "info", "", 0, **k),
    "VirtualList": lambda **k: ui.VirtualList(**k),
    "VirtualGrid": lambda **k: ui.VirtualGrid(**k),
    "ImageViewer": lambda **k: ui.ImageViewer(**k),
}


def sample(spec):
    """One top-level style value for a component, and the token it must reach."""
    if spec.colors:
        key = next(iter(spec.colors))
        return {key: RED}, ("color", spec.colors[key][0], RED)
    key = next(iter(spec.sizes))
    return {key: 21}, ("metric", spec.sizes[key][0], 21)


def reads(widget, spec, probe):
    kind, name, _ = probe
    merged = tokens(widget, spec.kind)
    return merged.color(name) if kind == "color" else merged.metric(name)


@pytest.mark.parametrize("name", sorted(FACTORIES))
def test_style_in_the_constructor_and_cleared_again(manager, qtbot, name):
    spec = SPECS["ContentDialog" if name == "ConfirmDialog" else name]
    style, probe = sample(spec)
    widget = FACTORIES[name](style=style)
    if isinstance(widget, QWidget):
        qtbot.addWidget(widget)
    assert widget.style_overrides() == style
    assert reads(widget, spec, probe) == probe[2]
    widget.set_style_overrides(None)
    base = current_theme().control(spec.kind)
    assert tokens(widget, spec.kind) is base


@pytest.mark.parametrize("name", sorted(FACTORIES))
def test_look(manager, qtbot, name):
    component = "ContentDialog" if name == "ConfirmDialog" else name
    spec = SPECS[component]
    style, probe = sample(spec)
    manager.register_look("probe", {component: style})
    widget = FACTORIES[name](look="probe")
    if isinstance(widget, QWidget):
        qtbot.addWidget(widget)
    assert widget.look() == "probe" and reads(widget, spec, probe) == probe[2]
    widget.set_look(None)
    assert tokens(widget, spec.kind) is current_theme().control(spec.kind)


@pytest.mark.parametrize("name", sorted(FACTORIES))
def test_a_typo_is_rejected(manager, name):
    with pytest.raises(ValueError, match="does not support"):
        FACTORIES[name](style={"sparkle": 3})


@pytest.mark.parametrize("name", sorted(FACTORIES))
def test_area(host, name):
    component = "ContentDialog" if name == "ConfirmDialog" else name
    if component in ("ContentDialog", "Menu"):
        pytest.skip("a window of its own, which areas do not reach")
    spec = SPECS[component]
    style, probe = sample(spec)
    area = QWidget(host)
    ui.set_area_style(area, {component: style})
    widget = FACTORIES[name]()
    widget.setParent(area)
    area.show()
    widget.show()
    widget._sync_style()
    assert reads(widget, spec, probe) == probe[2]


def test_tooltip(host):
    owner = QWidget(host)
    tip = ui.Tooltip(owner, "Hint", style={"background": DARK})
    assert tokens(tip._bubble, "tooltip").color("foreground") == "#FFFFFF"
    assert "vgf_style_id" in tip._bubble.styleSheet()
    tip.set_style_overrides(None)
    assert tip._bubble.styleSheet() == ""


def test_high_contrast_keeps_theme_colours_and_applies_sizes(manager, qtbot):
    widget = ui.Checkbox("x", style={"fill": RED, "gap": 21})
    qtbot.addWidget(widget)
    manager.set_preset("high-contrast")
    merged = tokens(widget, "checkbox")
    assert merged.color("checked_background") != RED and merged.metric("gap") == 21


def test_dark_mode_value(manager, qtbot):
    widget = ui.Slider("Volume", style={"fill": RED, "modes": {"dark": {"fill": BLUE}}})
    qtbot.addWidget(widget)
    manager.set_mode("dark")
    assert tokens(widget, "slider").color("fill") == BLUE


def test_state_value(manager, qtbot):
    widget = ui.Switch("x", style={"fill": RED, "states": {"hover": {"fill": BLUE}}})
    qtbot.addWidget(widget)
    merged = tokens(widget, "switch")
    assert merged.color("checked_background") == RED and merged.color("checked_hover") == BLUE


def test_a_fill_derives_its_hover(manager, qtbot):
    widget = ui.Switch("x", style={"fill": RED})
    qtbot.addWidget(widget)
    theme_hover = current_theme().control("switch").color("checked_hover")
    assert tokens(widget, "switch").color("checked_hover") not in (RED, theme_hover)


def test_a_state_the_component_does_not_have(manager):
    with pytest.raises(ValueError, match="Badge has no state 'hover'"):
        ui.Badge("x", style={"states": {"hover": {}}})


def test_a_key_the_state_does_not_take(manager):
    with pytest.raises(ValueError, match="does not support"):
        ui.TextInput(style={"states": {"focus": {"background": RED}}})


def test_a_state_only_key_at_the_top_level(manager):
    with pytest.raises(ValueError, match="can only be set for a state: disabled"):
        ui.Badge("x", style={"background": RED})


def test_parts_read_their_owners_style(manager, qtbot):
    bar = ui.StatusBar(style={"foreground": RED})
    qtbot.addWidget(bar)
    item = ui.StatusItem("Ready")
    bar.addWidget(item)
    assert tokens(item, "status_bar").color("foreground") == RED


def test_one_component_does_not_style_another(manager, qtbot):
    styled, plain = ui.Switch("a", style={"fill": RED}), ui.Switch("b")
    qtbot.addWidget(styled)
    qtbot.addWidget(plain)
    assert tokens(plain, "switch") is current_theme().control("switch")


# ---- drawn on screen ----

def pixel(host, widget, x, y):
    widget.ensurePolished()
    return host.grab().toImage().pixelColor(widget.x() + x, widget.y() + y).name()


def place(host, widget, w=300, h=40):
    widget.setParent(host)
    widget.setGeometry(10, 10, w, h)
    widget.show()
    return widget


def test_text_input_is_painted_and_restored(host):
    field = place(host, ui.TextInput())
    before = pixel(host, field, 200, 20)
    field.set_style_overrides({"background": RED})
    assert pixel(host, field, 200, 20) == RED
    field.set_style_overrides(None)
    assert pixel(host, field, 200, 20) == before and field.styleSheet() == ""


def test_icon_button_is_painted(host):
    button = place(host, ui.IconButton("search", "Search", style={"background": RED, "size": 60}), 60, 60)
    assert button.size().width() == 60
    assert pixel(host, button, 12, 30) == RED


def test_separator_is_painted(host):
    line = place(host, ui.Separator(style={"fill": RED, "thickness": 8}), 300, 8)
    assert pixel(host, line, 100, 4) == RED


def test_progress_bar_is_painted(host):
    bar = ui.ProgressBar(style={"fill": RED, "thickness": 20})
    bar.setValue(100)
    place(host, bar, 300, 20)
    assert pixel(host, bar, 150, 10) == RED


def test_app_style_sheet_is_left_alone(host):
    field = place(host, ui.TextInput())
    field.setStyleSheet("color: red;")
    field.set_style_overrides({"background": BLUE})
    assert field.styleSheet() == "color: red;"


# ---- labels on a styled card (ISSUES 4.43) ----

@pytest.mark.parametrize(("make", "kind"), [
    (lambda: ui.Checkbox("Remember me"), "checkbox"),
    (lambda: ui.Switch("Dark mode"), "switch"),
    (lambda: ui.RadioGroup("Size", [("s", "Small")]), "radio_group"),
])
def test_label_turns_readable_on_a_dark_card(host, make, kind):
    widget = make()
    card = ui.Card(widget, parent=host, style={"background": DARK})
    card.show()
    assert tokens(widget, kind).color("foreground") == "#FFFFFF"
    card.set_style_overrides(None)
    assert tokens(widget, kind) is current_theme().control(kind)


def test_styling_the_card_later_reaches_the_label(host):
    widget = ui.Checkbox("Remember me")
    card = ui.Card(widget, parent=host)
    card.show()
    card.set_style_overrides({"background": DARK})
    assert "color: #ffffff" in widget.styleSheet()


def test_own_foreground_beats_the_cards(host):
    widget = ui.Switch("x", style={"foreground": RED})
    ui.Card(widget, parent=host, style={"background": DARK}).show()
    assert tokens(widget, "switch").color("foreground") == RED


def test_text_takes_its_own_style(host):
    text = ui.Text("Hello", style={"foreground": RED, "font_size": 30})
    place(host, text)
    text.ensurePolished()
    assert text.palette().color(text.foregroundRole()).name() == RED
    assert text.font().pixelSize() == 30


def test_text_on_a_styled_section(host):
    text = ui.Text("Hello")
    section = ui.SettingsExpander("Advanced", text, expanded=True, style={"background": DARK}, parent=host)
    section.show()
    text._sync_surface()
    assert "#ffffff" in text.styleSheet().lower()


def test_layout_direction_still_works(manager, qtbot):
    widget = ui.Switch("x", style={"fill": RED})
    qtbot.addWidget(widget)
    widget.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    assert widget.layoutDirection() == Qt.LayoutDirection.RightToLeft


@pytest.mark.parametrize(("name", "height"), [
    ("TextInput", "height_md"), ("ComboBox", "height"), ("SegmentedControl", "height_md"), ("IconButton", "size"),
])
def test_radius_999_is_a_pill(manager, qtbot, name, height):
    widget = FACTORIES[name](style={"radius": 999})
    qtbot.addWidget(widget)
    kind = SPECS[name].kind
    assert tokens(widget, kind).metric("radius") == current_theme().control(kind).metric(height) // 2


def test_foreground_recolours_named_icons_on_nav_status_and_menu(host):
    nav = ui.NavigationView(parent=host, style={"foreground": RED})
    nav.add_page("home", "Home", ui.Page(), icon="home")
    nav.add_page("other", "Other", ui.Page(), icon="folder")
    nav.navigate("other")
    nav.show()
    home_grab = nav._routes["home"].button.grab().toImage()
    assert any(
        home_grab.pixelColor(x, y).name() == RED
        for x in range(home_grab.width())
        for y in range(home_grab.height())
    )

    bar = ui.StatusBar(parent=host, style={"foreground": RED})
    item = ui.StatusItem("Ready", icon="search")
    bar.addWidget(item)
    bar.show()
    item_grab = item.grab().toImage()
    assert any(
        item_grab.pixelColor(x, y).name() == RED
        for x in range(item_grab.width())
        for y in range(item_grab.height())
    )

    menu = ui.Menu(parent=host, style={"foreground": RED})
    menu.add_item("Find", icon="search")
    menu.popup(host.mapToGlobal(host.rect().topLeft()))
    menu_grab = menu.grab().toImage()
    menu.close()
    assert any(
        menu_grab.pixelColor(x, y).name() == RED
        for x in range(menu_grab.width())
        for y in range(menu_grab.height())
    )
