"""The gallery's Search screen: the flow works, and it is built from the public API only."""
import ast
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QFileDialog

from vgforma_ui import ThemeManager
from vgforma_ui.gallery import search_example
from vgforma_ui.gallery.search_example import SearchExample


@pytest.fixture
def screen(qapp, qtbot):
    ThemeManager.install(qapp, preset="mist", mode="light").set_reduced_motion(True)
    widget = SearchExample(delay_ms=60_000)
    qtbot.addWidget(widget)
    widget.resize(900, 900)
    widget.show()
    QApplication.processEvents()
    return widget


def results(screen, query="ring"):
    screen.search_text(query)
    screen.finish()
    return screen


def test_only_the_public_api_is_used():
    tree = ast.parse(Path(search_example.__file__).read_text(encoding="utf-8"))
    modules = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module}
    modules |= {name.name for node in ast.walk(tree) if isinstance(node, ast.Import) for name in node.names}
    assert {m for m in modules if m.startswith("vgforma_ui")} == {"vgforma_ui"}


def test_starts_at_home(screen):
    assert screen.state == "home" and screen.hero.isVisible()


def test_enter_starts_a_search(screen, qtbot):
    screen.box.setText("bridal ring")
    qtbot.keyClick(screen.box, Qt.Key.Key_Return)
    assert screen.state == "searching" and screen.searching_for.text() == "bridal ring"


def test_an_empty_search_stays_home(screen, qtbot):
    qtbot.keyClick(screen.box, Qt.Key.Key_Return)
    assert screen.state == "home"


def test_cancel(screen):
    screen.search_text("ring")
    screen.cancel_button.click()
    assert screen.state == "home" and not screen._timer.isActive()


def test_the_search_finishes_by_itself(screen, qtbot):
    screen._timer.setInterval(0)
    screen.search_text("ring")
    qtbot.waitUntil(lambda: screen.state == "results")


def test_typed_results_have_no_photo_controls(screen):
    results(screen)
    assert not screen.refine_row.isVisible() and not screen.crop.isVisible() and not screen.thumb.isVisible()


def test_photo_results_have_them(screen):
    screen.search_photo("bangle.jpg")
    screen.finish()
    assert screen.refine_row.isVisible() and screen.crop.isVisible() and screen.thumb.isVisible()


def test_counts(screen):
    results(screen)
    assert [screen.bands.tabText(i) for i in range(4)] == ["All 12", "Strong 4", "Likely 5", "Weak 3"]


def test_band_filter(screen):
    results(screen)
    screen.bands.set_current_key("strong")
    assert [d.code for d in screen.shown] == ["1M94A", "1M95C", "2K11B", "2K14A"]


def test_type_filter_updates_the_counts(screen):
    results(screen)
    screen.kind.setCurrentIndex(2)
    assert len(screen.shown) == 3 and screen.bands.tabText(0) == "All 3"


def test_minimum_match(screen):
    results(screen)
    screen.minimum.setValue(90)
    assert [d.code for d in screen.shown] == ["1M94A", "1M95C"]


def test_filters_hiding_everything(screen):
    results(screen)
    screen.kind.setCurrentIndex(2)
    screen.minimum.setValue(95)
    assert screen.body.currentWidget() is screen.empty and screen.empty.action() == "Show all matches"
    screen.empty.action_triggered.emit()
    assert len(screen.shown) == 12


def test_no_matches_at_all(screen):
    results(screen, "nothing")
    assert screen.body.currentWidget() is screen.empty and screen.empty.action() == "New search"
    screen.empty.action_triggered.emit()
    assert screen.state == "home"


def test_new_search_goes_home_and_clears_the_box(screen):
    screen.box.setText("ring")
    results(screen)
    screen.back.click()
    assert screen.state == "home" and screen.box.text() == ""


def test_a_new_search_starts_with_clean_filters(screen):
    results(screen)
    screen.minimum.setValue(90)
    screen.bands.set_current_key("strong")
    results(screen, "bangle")
    assert screen.minimum.value() == 0 and screen.bands.current_key() == "all" and len(screen.shown) == 12


def test_choosing_a_photo(screen, tmp_path, monkeypatch):
    photo = tmp_path / "pendant.jpg"
    photo.write_bytes(b"x")
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a: (str(photo), ""))
    screen.new_photo.click()
    assert screen.state == "searching" and screen.searching_for.text() == "pendant.jpg"


def test_the_grid_reflows(screen):
    results(screen)

    def columns_at(width):
        screen.resize(width, 900)
        for _ in range(4):
            QApplication.processEvents()
        return screen.grid._columns

    wide, narrow = columns_at(1300), columns_at(620)
    assert wide >= 5 and narrow <= 3
