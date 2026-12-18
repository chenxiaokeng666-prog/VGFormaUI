"""NavigationView: trailing content, status dots, slots, collapsible sections and nested routes."""
import pytest
import shiboken6
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QApplication, QWidget

from vgforma_ui import Badge, Button, NavigationView, Row, Text, ThemeManager


@pytest.fixture
def host(qapp, qtbot):
    ThemeManager.install(qapp, preset="mist", mode="light").set_reduced_motion(True)
    widget = QWidget()
    qtbot.addWidget(widget)
    widget.resize(900, 700)
    widget.show()
    return widget


def settle():
    for _ in range(3):
        QApplication.processEvents()


@pytest.fixture
def nav(host):
    view = NavigationView(host)
    view.setGeometry(0, 0, 900, 700)
    view.add_page("home", "Home", QWidget(), icon="home")
    view.add_page("models", "Models", QWidget(), icon="grid", trailing="9", reserve="999")
    view.show()
    settle()
    return view


def button(nav, key):
    return nav._routes[key].button


def add(nav, key, **kwargs):
    nav.add_page(key, key.title(), QWidget(), icon="folder", **kwargs)
    settle()
    return button(nav, key)


# ---- 1. trailing content ----

def test_trailing_text_is_the_description(nav):
    assert button(nav, "models").accessibleName() == "Models"
    assert button(nav, "models").accessibleDescription() == "9"


def test_a_label_replaces_the_bare_number(nav):
    nav.set_trailing("models", "12", label="12 models")
    assert button(nav, "models").accessibleDescription() == "12 models"


def test_reserved_room_does_not_change_with_the_count(nav):
    row = button(nav, "models")
    before = row.trailing_width()
    for value in ("12", "128", "999"):
        nav.set_trailing("models", value, reserve="999")
        assert row.trailing_width() == before


def test_without_a_reserve_the_room_follows_the_text(nav):
    row = button(nav, "models")
    nav.set_trailing("models", "9")
    narrow = row.trailing_width()
    nav.set_trailing("models", "99999")
    assert row.trailing_width() > narrow


def test_labels_start_at_the_same_x_with_and_without_trailing(nav):
    a, b = button(nav, "home"), button(nav, "models")
    assert a.iconSize() == b.iconSize() and a.x() == b.x()


def test_a_badge_sits_inside_the_end_of_the_row(nav):
    badge = Badge("AI", tone="accent")
    nav.set_trailing("models", badge)
    settle()
    row = button(nav, "models")
    assert badge.parentWidget() is row and badge.isVisible()
    assert badge.geometry().center().x() > row.width() / 2 and row.rect().contains(badge.geometry())


def test_a_badge_is_read_with_the_row(nav):
    nav.set_trailing("models", Badge("AI"))
    assert button(nav, "models").accessibleDescription() == "AI"


def test_clicking_the_badge_selects_the_row(nav, qtbot):
    add(nav, "agents", trailing=Badge("AI"))
    row = button(nav, "agents")
    badge = row._trailing_widget
    assert badge.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    assert row.childAt(badge.geometry().center()) is None


def test_removing_trailing_content(nav):
    nav.set_trailing("models", None)
    assert button(nav, "models").trailing_width() == 0 and button(nav, "models").accessibleDescription() == ""


def test_a_long_label_cannot_push_trailing_content_out(nav):
    nav.add_page("long", "A very long route label that will not fit in any sidebar", QWidget(), icon="tag",
                 trailing="12")
    settle()
    row = button(nav, "long")
    assert row.width() <= nav._sidebar.width()


def test_status_dot_has_a_label(nav):
    nav.set_status("models", "Needs attention")
    assert button(nav, "models").accessibleDescription() == "9, Needs attention"
    nav.set_status("models", None)
    assert button(nav, "models").accessibleDescription() == "9"


@pytest.mark.parametrize(("label", "tone"), [(" ", "danger"), ("Offline", "purple")])
def test_bad_status(nav, label, tone):
    with pytest.raises(ValueError):
        nav.set_status("home", label, tone=tone)


def test_status_dot_is_drawn(nav):
    row = button(nav, "home")
    before = row.grab().toImage()
    nav.set_status("home", "Needs attention")
    settle()
    assert row.grab().toImage() != before


def test_compact_hides_trailing_content(nav):
    badge = Badge("AI")
    nav.set_trailing("home", badge)
    nav.set_compact(True)
    settle()
    assert not badge.isVisible() and button(nav, "models").trailing_width() == 0


# ---- 2. slots ----

def test_header_replaces_the_title_row(nav):
    header = Text("Grove")
    nav.set_header(header)
    settle()
    assert header.isVisible() and not nav._header.isVisible()


def test_compact_brings_the_toggle_back(nav):
    header = Text("Grove")
    nav.set_header(header)
    nav.set_compact(True)
    settle()
    assert nav.toggle.isVisible() and not header.isVisible()
    nav.set_compact(False)
    settle()
    assert header.isVisible() and not nav.toggle.isVisible()


def test_removing_the_header(nav):
    nav.set_header(Text("Grove"))
    nav.set_header(None)
    settle()
    assert nav.toggle.isVisible()


def test_a_widget_between_routes(nav):
    widget = Text("New work item")
    nav.add_widget(widget)
    after = add(nav, "after")
    top = widget.mapTo(nav, QPoint()).y()
    assert button(nav, "models").mapTo(nav, QPoint()).y() < top < after.mapTo(nav, QPoint()).y()
    nav.set_compact(True)
    settle()
    assert not widget.isVisible()


def test_footer_stays_below_the_list(nav):
    widget = Text("Usage")
    nav.add_footer(widget)
    settle()
    assert widget.mapTo(nav, QPoint()).y() > nav.height() / 2


def test_routes_side_by_side(nav):
    add(nav, "inbox")
    ask = add(nav, "ask", beside=True)
    inbox = button(nav, "inbox")
    assert ask.mapTo(nav, QPoint()).y() == inbox.mapTo(nav, QPoint()).y()
    assert ask.mapTo(nav, QPoint()).x() > inbox.mapTo(nav, QPoint()).x()


def test_side_by_side_routes_share_the_selection(nav):
    add(nav, "inbox")
    ask = add(nav, "ask", beside=True)
    nav.navigate("ask")
    assert ask.isChecked() and not button(nav, "inbox").isChecked()


def test_side_by_side_routes_stack_when_compact(nav):
    add(nav, "inbox")
    ask = add(nav, "ask", beside=True)
    nav.set_compact(True)
    settle()
    assert ask.mapTo(nav, QPoint()).y() > button(nav, "inbox").mapTo(nav, QPoint()).y()


def test_beside_needs_a_previous_route(host):
    view = NavigationView(host)
    with pytest.raises(ValueError, match="beside"):
        view.add_page("a", "A", QWidget(), icon="home", beside=True)
    assert view.current_route() is None


def test_beside_cannot_be_a_footer_route(nav):
    with pytest.raises(ValueError, match="beside"):
        nav.add_page("a", "A", QWidget(), icon="home", beside=True, footer=True)


def test_sidebar_width(nav):
    themed = nav._sidebar.width()
    nav.set_sidebar_width(300)
    settle()
    assert nav._sidebar.width() == 300
    nav.set_sidebar_width(None)
    settle()
    assert nav._sidebar.width() == themed


@pytest.mark.parametrize("value", [0, -1, "300"])
def test_bad_sidebar_width(nav, value):
    with pytest.raises(ValueError):
        nav.set_sidebar_width(value)


# ---- 3. sections ----

@pytest.fixture
def sectioned(nav):
    nav.add_section("Accounts", collapsible=True)
    add(nav, "savings")
    add(nav, "loans")
    nav.add_section("Goals")
    add(nav, "budget")
    return nav


def test_folding_a_section_hides_its_routes_only(sectioned):
    sectioned.set_section_expanded("Accounts", False)
    settle()
    assert not button(sectioned, "savings").isVisible() and not button(sectioned, "loans").isVisible()
    assert button(sectioned, "budget").isVisible() and button(sectioned, "home").isVisible()


def test_the_section_header_toggles_it(sectioned, qtbot):
    header = sectioned._sections["Accounts"].header
    qtbot.mouseClick(header, Qt.MouseButton.LeftButton)
    assert not sectioned.is_section_expanded("Accounts")
    qtbot.keyClick(header, Qt.Key.Key_Space)
    assert sectioned.is_section_expanded("Accounts")


def test_folding_keeps_the_selected_page(sectioned):
    sectioned.navigate("loans")
    changes = []
    sectioned.route_changed.connect(changes.append)
    sectioned.set_section_expanded("Accounts", False)
    assert sectioned.current_route() == "loans" and changes == []


def test_navigating_unfolds_the_section(sectioned):
    sectioned.set_section_expanded("Accounts", False)
    sectioned.navigate("savings")
    assert sectioned.is_section_expanded("Accounts")


def test_starting_folded(nav):
    nav.add_section("Later", collapsible=True, expanded=False)
    row = add(nav, "someday")
    assert not row.isVisible()


def test_a_plain_section_cannot_fold(sectioned):
    with pytest.raises(ValueError, match="not collapsible"):
        sectioned.set_section_expanded("Goals", False)


def test_duplicate_section(sectioned):
    with pytest.raises(ValueError, match="already exists"):
        sectioned.add_section("Goals")


def test_compact_shows_folded_routes(sectioned):
    sectioned.set_section_expanded("Accounts", False)
    sectioned.set_compact(True)
    settle()
    assert button(sectioned, "savings").isVisible()
    sectioned.set_compact(False)
    settle()
    assert not button(sectioned, "savings").isVisible()


# ---- 3. nested routes ----

@pytest.fixture
def nested(nav):
    add(nav, "transactions", disclosure=True)
    add(nav, "income", parent="transactions", trailing="12")
    add(nav, "expenses", parent="transactions")
    add(nav, "bills")
    return nav


def test_children_are_indented(nested):
    parent, child = button(nested, "transactions"), button(nested, "income")
    assert child.mapTo(nested, QPoint()).x() > parent.mapTo(nested, QPoint()).x()


def test_children_sit_between_their_parent_and_the_next_route(nested):
    y = {k: button(nested, k).mapTo(nested, QPoint()).y() for k in ("transactions", "income", "expenses", "bills")}
    assert y["transactions"] < y["income"] < y["expenses"] < y["bills"]


def test_activating_the_parent_does_not_fold_it(nested, qtbot):
    qtbot.mouseClick(button(nested, "transactions"), Qt.MouseButton.LeftButton)
    assert nested.current_route() == "transactions" and nested.is_expanded("transactions")


def test_the_chevron_folds_without_navigating(nested, qtbot):
    nested.navigate("home")
    qtbot.mouseClick(nested._routes["transactions"].disclosure, Qt.MouseButton.LeftButton)
    settle()
    assert nested.current_route() == "home" and not nested.is_expanded("transactions")
    assert not button(nested, "income").isVisible()


def test_folding_a_parent_keeps_the_selected_child(nested):
    nested.navigate("expenses")
    nested.set_expanded("transactions", False)
    assert nested.current_route() == "expenses"


def test_navigating_to_a_child_unfolds_the_parent(nested):
    nested.set_expanded("transactions", False)
    nested.navigate("income")
    assert nested.is_expanded("transactions")


def test_focus_moves_to_the_chevron_when_its_rows_are_hidden(nested, host):
    host.activateWindow()
    child = button(nested, "income")
    child.setFocus()
    settle()
    assert child.hasFocus()
    nested.set_expanded("transactions", False)
    settle()
    assert nested._routes["transactions"].disclosure.hasFocus()


def test_the_chevron_says_what_it_will_do(nested):
    chevron = nested._routes["transactions"].disclosure
    assert chevron.accessibleName() == "Collapse Transactions"
    nested.set_expanded("transactions", False)
    assert chevron.accessibleName() == "Expand Transactions"


def test_only_a_disclosure_route_can_fold(nested):
    with pytest.raises(ValueError, match="disclosure"):
        nested.set_expanded("bills", False)


def test_a_parent_without_disclosure(nav):
    add(nav, "core")
    child = add(nav, "cycles", parent="core")
    assert child.isVisible() and nav.is_expanded("core")


def test_unknown_parent(nav):
    with pytest.raises(ValueError, match="parent"):
        nav.add_page("x", "X", QWidget(), icon="tag", parent="nope")
    assert "x" not in nav._routes


def test_two_levels(nested):
    grandchild = add(nested, "salary", parent="income")
    assert grandchild.mapTo(nested, QPoint()).x() > button(nested, "income").mapTo(nested, QPoint()).x()
    nested.set_expanded("transactions", False)
    settle()
    assert not grandchild.isVisible()


def test_branch_lines_are_optional(nested):
    branch = nested._routes["transactions"].branch
    without = branch.grab().toImage()
    nested.set_branch_lines(True)
    settle()
    assert branch.grab().toImage() != without


def test_compact_removes_the_indent(nested):
    nested.set_compact(True)
    settle()
    assert button(nested, "income").mapTo(nested, QPoint()).x() == button(nested, "home").mapTo(nested, QPoint()).x()


# ---- replacing the header never deletes what is being set ----

def _flush_deletes():
    from PySide6.QtCore import QCoreApplication, QEvent
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    QCoreApplication.processEvents()


@pytest.fixture
def bare_nav(qapp, qtbot):
    ThemeManager.install(qapp)
    view = NavigationView()
    qtbot.addWidget(view)
    view.show()
    return view


def test_setting_the_same_header_twice_keeps_it(bare_nav):
    header = Button("Workspace")
    bare_nav.set_header(header)
    bare_nav.set_header(header)
    _flush_deletes()
    assert shiboken6.isValid(header) and header.isVisible()
    bare_nav.set_compact(True)
    bare_nav.set_compact(False)


def test_wrapping_the_current_header_keeps_it(bare_nav):
    header = Button("Workspace")
    bare_nav.set_header(header)
    row = Row(header)
    bare_nav.set_header(row)
    _flush_deletes()
    assert shiboken6.isValid(header) and row.isAncestorOf(header) and header.isVisible()


def test_unwrapping_the_header_keeps_it(bare_nav):
    header = Button("Workspace")
    row = Row(header)
    bare_nav.set_header(row)
    bare_nav.set_header(header)
    _flush_deletes()
    assert shiboken6.isValid(header) and header.isVisible() and not shiboken6.isValid(row)


def test_a_replaced_header_is_still_deleted(bare_nav):
    old = Button("Old")
    bare_nav.set_header(old)
    bare_nav.set_header(Button("New"))
    _flush_deletes()
    assert not shiboken6.isValid(old)


def test_arrows_move_focus_without_changing_route_until_activated(nested, host, qtbot):
    host.activateWindow()
    nested.navigate("home")
    home_btn = button(nested, "home")
    home_btn.setFocus()
    settle()

    qtbot.keyClick(home_btn, Qt.Key.Key_Down)
    settle()
    assert nested.current_route() == "home"
    assert button(nested, "models").hasFocus()

    # Right/Left must not switch routes either.
    qtbot.keyClick(button(nested, "models"), Qt.Key.Key_Right)
    settle()
    assert nested.current_route() == "home"

    # End reaches the last visible route without changing selection.
    qtbot.keyClick(button(nested, "models"), Qt.Key.Key_End)
    settle()
    assert nested.current_route() == "home"
    assert button(nested, "bills").hasFocus()

    # Enter activates the focused route.
    qtbot.keyClick(button(nested, "bills"), Qt.Key.Key_Return)
    settle()
    assert nested.current_route() == "bills"

    # Collapsing skips hidden nested routes when moving focus with arrows.
    nested.set_expanded("transactions", False)
    settle()
    qtbot.keyClick(button(nested, "bills"), Qt.Key.Key_Up)
    settle()
    assert button(nested, "transactions").hasFocus()
    qtbot.keyClick(button(nested, "transactions"), Qt.Key.Key_Space)
    settle()
    assert nested.current_route() == "transactions"
