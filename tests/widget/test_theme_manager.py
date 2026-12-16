import pytest

from vgforma_ui import TextInput, ThemeError, ThemeManager, current_theme
from vgforma_ui.theme.manager import BEGIN, END


def test_install_requires_application(monkeypatch):
    from PySide6.QtWidgets import QApplication

    monkeypatch.setattr(QApplication, "instance", staticmethod(lambda: None))
    with pytest.raises(RuntimeError):
        ThemeManager.install()


def test_install_keeps_host_stylesheet(qapp):
    qapp.setStyleSheet("QLabel#host { color: red; }")
    ThemeManager.install(qapp, mode="light")
    sheet = qapp.styleSheet()
    assert sheet.startswith("QLabel#host { color: red; }")
    assert sheet.count(BEGIN) == 1 and END in sheet

    # The host changes its sheet later; the next theme change keeps that too, still with one block.
    qapp.setStyleSheet(qapp.styleSheet() + "\nQLabel#later { color: blue; }")
    ThemeManager.instance().set_mode("dark")
    sheet = qapp.styleSheet()
    assert "QLabel#host" in sheet and "QLabel#later" in sheet
    assert sheet.count(BEGIN) == 1

    ThemeManager.instance().uninstall()
    assert BEGIN not in qapp.styleSheet()
    assert "QLabel#host" in qapp.styleSheet()


def test_one_signal_per_change_and_revision(qapp, qtbot):
    theme = ThemeManager.install(qapp, mode="light")
    first = theme.snapshot.revision
    with qtbot.waitSignal(theme.theme_changed) as blocker:
        theme.set_mode("dark")
    assert blocker.args[0].mode == "dark"
    assert theme.snapshot.revision == first + 1

    seen = []
    theme.theme_changed.connect(seen.append)
    theme.set_overrides({"color.accent": "#225588"})
    assert len(seen) == 1
    assert current_theme().color("accent") == "#225588"
    assert current_theme().color("focus") == "#225588"  # alias follows the override


def test_invalid_theme_keeps_previous(qapp):
    theme = ThemeManager.install(qapp, preset="enterprise", mode="light")
    before_sheet, before_rev = qapp.styleSheet(), theme.snapshot.revision
    with pytest.raises(ThemeError):
        theme.load_theme({"schema_version": 1, "id": "bad", "extends": "minimal",
                          "modes": {"light": {"color": {"text": "nope"}}}})
    with pytest.raises(ThemeError):
        theme.set_overrides({"radius.md": 5000})
    assert theme.theme_id == "enterprise"
    assert theme.snapshot.revision == before_rev
    assert qapp.styleSheet() == before_sheet


def test_theme_change_keeps_widget_state(qapp, qtbot):
    theme = ThemeManager.install(qapp, mode="light")
    field = TextInput("typed by the user")
    qtbot.addWidget(field)
    field.setSelection(0, 5)
    theme.set_preset("enterprise")
    theme.set_mode("dark")
    assert field.text() == "typed by the user"
    assert field.selectedText() == "typed"


def test_reduced_motion(qapp):
    theme = ThemeManager.install(qapp, mode="light")
    assert current_theme().motion("normal") == 180
    theme.set_reduced_motion(True)
    assert current_theme().motion("normal") == 0


def test_default_theme_without_manager():
    assert ThemeManager.instance() is None
    assert current_theme().theme_id == "minimal"


def test_first_install_publishes_snapshot_before_notification(qapp):
    from vgforma_ui.theme.manager import theme_bus

    seen = []

    def observe(snapshot):
        seen.append((snapshot, current_theme()))

    theme_bus().changed.connect(observe)
    try:
        with pytest.raises(ThemeError):
            ThemeManager.install(qapp, theme={"id": "broken"})
        assert ThemeManager.instance() is None
        manager = ThemeManager.install(qapp, mode="dark")
        assert seen == [(manager.snapshot, manager.snapshot)]
    finally:
        theme_bus().changed.disconnect(observe)


def test_reapply_after_host_replaces_sheet(qapp):
    manager = ThemeManager.install(qapp, mode="light")
    original = manager.snapshot
    seen = []
    manager.theme_changed.connect(seen.append)
    host = "QLabel#later { color: green; }"
    qapp.setStyleSheet(host)
    manager.reapply_stylesheet()
    manager.reapply_stylesheet()
    assert qapp.styleSheet().startswith(host)
    assert qapp.styleSheet().count(BEGIN) == 1
    assert manager.snapshot is original and not seen
    manager.uninstall()
    assert qapp.styleSheet() == host
    with pytest.raises(RuntimeError):
        manager.reapply_stylesheet()
