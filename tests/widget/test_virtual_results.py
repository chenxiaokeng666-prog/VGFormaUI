"""Result counts (5.12), badge colours (5.13) and the empty state (5.14) of VirtualList and VirtualGrid."""
import threading

import pytest
import shiboken6
from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget

from vgforma_ui import (
    Button,
    EmptyState,
    ListItem,
    PageResult,
    SequenceProvider,
    ThemeManager,
    TileBadge,
    VirtualGrid,
    VirtualList,
)
from vgforma_ui.data.grid_view import _badge_colors
from vgforma_ui.theme.colors import contrast_ratio
from vgforma_ui.theme.manager import current_theme


def rows(count):
    return [ListItem(i, f"Row {i}") for i in range(count)]


class Source:
    """An async source. With ``gated``, it answers only after ``release()``."""

    def __init__(self, count=25, *, total="exact", gated=False, error=None):
        self.items = rows(count)
        self.total_hint = count if total == "exact" else total
        self.error = error
        self.gate = threading.Event()
        if not gated:
            self.gate.set()

    def release(self):
        self.gate.set()

    def fetch_page(self, offset, limit, cancel):
        while not self.gate.wait(0.005):
            if cancel.cancelled:
                return PageResult([])
        if self.error:
            raise self.error
        return PageResult(self.items[offset:offset + limit], total=self.total_hint)


@pytest.fixture(params=[VirtualList, VirtualGrid], ids=["list", "grid"])
def make(request, qapp, qtbot):
    ThemeManager.install(qapp, preset="mist", mode="light").set_reduced_motion(True)
    views, sources = [], []  # qtbot holds widgets weakly

    def build(provider=None, page_size=10):
        if isinstance(provider, Source):
            sources.append(provider)
        view = request.param(page_size=page_size)
        qtbot.addWidget(view)
        views.append(view)
        view.resize(600, 500)
        view.show()
        if provider is not None:
            view.set_provider(provider)
            view.list_model().fetchMore()
        return view

    yield build
    for source in sources:
        source.release()


def settle(view, qtbot):
    qtbot.waitUntil(lambda: not view.is_loading())
    for _ in range(3):
        QApplication.processEvents()


# ---- 5.12 result count ----

def test_no_provider_no_total(make):
    assert make().total() is None


def test_total_from_a_sequence(make):
    assert make(SequenceProvider(rows(1458))).total() == 1458


def test_total_from_the_first_async_page(make, qtbot):
    view = make(Source(1458))
    qtbot.waitUntil(lambda: view.total() == 1458)
    assert view.list_model().loaded_count() < 1458


def test_total_is_unknown_while_the_first_page_loads(make):
    assert make(Source(gated=True)).total() is None


def test_a_source_that_does_not_know_its_total_reports_it_at_the_end(make, qtbot):
    view = make(Source(25, total=None))
    model = view.list_model()
    settle(view, qtbot)
    while model.canFetchMore():
        model.fetchMore()
        settle(view, qtbot)
    assert view.total() == 25


def test_a_total_that_overstated_is_corrected_at_the_end(make, qtbot):
    view = make(Source(5, total=999))
    qtbot.waitUntil(lambda: view.total() == 5)


def test_total_changed(make, qtbot):
    view = make()
    seen = []
    view.total_changed.connect(seen.append)
    view.set_provider(SequenceProvider(rows(3)))
    view.list_model().fetchMore()
    assert seen == [3]
    view.set_provider(None)
    assert seen == [3, None]


def test_a_new_provider_forgets_the_old_total(make, qtbot):
    view = make(SequenceProvider(rows(40)))
    view.set_provider(Source(gated=True))
    assert view.total() is None


# ---- 5.14 empty state ----

@pytest.fixture
def empty():
    return EmptyState("No designs found", message="Try a different search.", icon="search")


def test_shows_when_a_query_has_no_results(make, qtbot, empty):
    view = make(Source(0))
    view.set_empty_widget(empty)
    qtbot.waitUntil(empty.isVisible)
    assert view.empty_widget() is empty


def test_fills_the_view(make, qtbot, empty):
    view = make(SequenceProvider([]))
    view.set_empty_widget(empty)
    qtbot.waitUntil(lambda: empty.isVisible() and empty.geometry() == view.viewport().geometry())
    view.resize(420, 380)
    qtbot.waitUntil(lambda: empty.geometry() == view.viewport().geometry())


def test_hidden_without_a_provider(make, empty):
    view = make()
    view.set_empty_widget(empty)
    assert not empty.isVisible()


def test_hidden_while_loading(make, qtbot, empty):
    source = Source(0, gated=True)
    view = make(source)
    view.set_empty_widget(empty)
    qtbot.wait(80)
    assert not empty.isVisible()
    source.release()
    qtbot.waitUntil(empty.isVisible)


def test_hidden_when_there_are_results(make, qtbot, empty):
    view = make(Source(5))
    view.set_empty_widget(empty)
    settle(view, qtbot)
    assert not empty.isVisible()


def test_hidden_after_a_failure(make, qtbot, empty):
    view = make(Source(0, error=OSError("unplugged")))
    view.set_empty_widget(empty)
    qtbot.waitUntil(lambda: view.error() is not None)
    assert not empty.isVisible()


def test_hides_again_for_the_next_query(make, qtbot, empty):
    view = make(SequenceProvider([]))
    view.set_empty_widget(empty)
    qtbot.waitUntil(empty.isVisible)
    view.set_provider(Source(gated=True))
    assert not empty.isVisible()


def test_its_button_works(make, qtbot):
    holder = QWidget()
    button = Button("Clear filters", holder)
    QVBoxLayout(holder).addWidget(button)
    clicked = []
    button.clicked.connect(lambda: clicked.append(1))
    view = make(SequenceProvider([]))
    view.set_empty_widget(holder)
    qtbot.waitUntil(button.isVisible)
    button.click()
    assert clicked == [1]


def flush_deletes():
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    QCoreApplication.processEvents()


def test_setting_the_same_widget_twice_keeps_it(make, empty):
    view = make()
    view.set_empty_widget(empty)
    view.set_empty_widget(empty)
    flush_deletes()
    assert shiboken6.isValid(empty)


def test_wrapping_the_current_widget_keeps_it(make):
    view = make()
    label = QLabel("Nothing here")
    view.set_empty_widget(label)
    holder = QWidget()
    QVBoxLayout(holder).addWidget(label)
    view.set_empty_widget(holder)
    flush_deletes()
    assert shiboken6.isValid(label) and holder.isAncestorOf(label)


def test_a_replaced_widget_is_deleted(make):
    view = make()
    old = QLabel("Old")
    view.set_empty_widget(old)
    view.set_empty_widget(QLabel("New"))
    flush_deletes()
    assert not shiboken6.isValid(old)


def test_none_removes_it(make, qtbot, empty):
    view = make(SequenceProvider([]))
    view.set_empty_widget(empty)
    view.set_empty_widget(None)
    flush_deletes()
    assert view.empty_widget() is None and not shiboken6.isValid(empty)


def test_a_widget_deleted_by_the_app_is_forgotten(make, empty):
    view = make()
    view.set_empty_widget(empty)
    shiboken6.delete(empty)
    view.set_provider(SequenceProvider([]))
    view.list_model().fetchMore()
    assert view.empty_widget() is None


# ---- 5.13 badge colours ----

VGLENSE_BANDS = ["#7C3AED", "#16A34A", "#0D9488", "#E5B869", "#2563EB", "#64748B", "#475569", "#0369A1"]


@pytest.fixture
def theme(qapp):
    manager = ThemeManager.install(qapp, preset="mist", mode="light")
    yield manager
    manager.set_preset("mist")


@pytest.mark.parametrize("color", VGLENSE_BANDS)
def test_custom_colour_is_the_fill_with_the_more_readable_text(theme, color):
    fill, text, _border = _badge_colors(TileBadge("Match", color=color), current_theme())
    other = "#000000" if text == "#FFFFFF" else "#FFFFFF"
    assert fill == color and contrast_ratio(text, color) >= contrast_ratio(other, color)


def test_dark_text_on_gold_and_light_text_on_purple(theme):
    assert _badge_colors(TileBadge("Strong", color="#E5B869"), current_theme())[1] == "#000000"
    assert _badge_colors(TileBadge("Confirmed", color="#7C3AED"), current_theme())[1] == "#FFFFFF"


def test_without_a_colour_the_tone_is_used(theme):
    fill, text, border = _badge_colors(TileBadge("New", tone="success"), current_theme())
    assert text == border and fill != text


def test_high_contrast_ignores_the_custom_colour(theme):
    theme.set_preset("high-contrast")
    badge = TileBadge("Strong", tone="success", color="#E5B869")
    assert _badge_colors(badge, current_theme()) == _badge_colors(TileBadge("Strong", tone="success"), current_theme())


@pytest.mark.parametrize("color", ["gold", "#E5B86980", "#12345", "E5B869"])
def test_only_opaque_hex_is_accepted(color):
    with pytest.raises(ValueError):
        TileBadge("Strong", color=color)
