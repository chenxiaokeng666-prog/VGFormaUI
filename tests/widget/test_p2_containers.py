"""Tests for Expander (4.37), Flyout (4.22), and TabView (4.28)."""
from __future__ import annotations

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel

from vgforma_ui import Button, Expander, Flyout, TabView, ThemeManager


def test_expander_toggles_and_supports_card_or_plain(qapp, qtbot):
    ThemeManager.install(qapp)
    body = QLabel("Hidden details")
    exp = Expander("Details", body, expanded=False, card=True)
    qtbot.addWidget(exp)
    exp.show()
    assert exp.content() is body
    assert not exp.is_expanded()

    seen = []
    exp.expanded_changed.connect(seen.append)
    exp.set_expanded(True)
    assert exp.is_expanded() and seen == [True]

    plain = Expander("Plain", QLabel("Text"), card=False)
    qtbot.addWidget(plain)
    assert plain.property("vgf") == "settings-expander-plain"


def test_flyout_opens_near_anchor_and_closes_on_escape(qapp, qtbot):
    ThemeManager.install(qapp)
    anchor = Button("Options")
    qtbot.addWidget(anchor)
    anchor.show()

    content = QLabel("Quick actions")
    flyout = Flyout(content, title="Actions")
    qtbot.addWidget(flyout)

    closed = []
    flyout.closed.connect(lambda: closed.append(True))

    flyout.show_near(anchor)
    assert flyout.isVisible() and flyout.content() is content

    qtbot.keyClick(flyout, Qt.Key.Key_Escape)
    assert not flyout.isVisible() and closed == [True]


def test_tab_view_add_switch_close_and_new_tab(qapp, qtbot):
    ThemeManager.install(qapp)
    tabs = TabView(addable=True)
    qtbot.addWidget(tabs)
    tabs.show()

    changed, closed, added = [], [], []
    tabs.tab_changed.connect(changed.append)
    tabs.tab_closed.connect(closed.append)
    tabs.add_requested.connect(lambda: added.append(True))

    p1, p2 = QLabel("One"), QLabel("Two")
    tabs.add_tab("one", "First", p1, closable=False)
    tabs.add_tab("two", "Second", p2, icon="search")
    assert tabs.tab_keys() == ["one", "two"]
    assert tabs.current_key() == "one"

    tabs.set_current_key("two")
    assert tabs.current_key() == "two" and "two" in changed

    tabs.set_tab_title("two", "Renamed")
    tabs._on_close_requested(1)
    assert tabs.tab_keys() == ["one"] and closed == ["two"]

    tabs._add_btn.click()
    assert added == [True]

    with pytest.raises(KeyError):
        tabs.set_current_key("missing")
