"""VirtualList over a provider that fetches in the background (5.1)."""
import threading
import time

import pytest
from PySide6.QtTest import QAbstractItemModelTester

from vgforma_ui import CancelToken, ListItem, PageResult, SequenceProvider, ThemeManager, VirtualList
from vgforma_ui.data.list_view import LazyListModel


class Source:
    """Rows ``name 0..count``. With ``gated``, each request waits until the test calls ``release()``."""

    def __init__(self, name="row", count=25, *, gated=False, total=None, cooperative=True):
        self.name, self.count, self.total_hint, self.cooperative = name, count, total, cooperative
        self.gate = threading.Event()
        if not gated:
            self.gate.set()
        self.calls = []
        self.threads = []
        self.tokens = []
        self.error = None

    def release(self):
        self.gate.set()

    def fetch_page(self, offset, limit, cancel):
        self.calls.append((offset, limit))
        self.threads.append(threading.current_thread())
        self.tokens.append(cancel)
        deadline = time.monotonic() + 10
        while not self.gate.wait(0.005):
            if (self.cooperative and cancel.cancelled) or time.monotonic() > deadline:
                break
        if self.error is not None:
            raise self.error
        end = min(offset + limit, self.count)
        return PageResult([ListItem(i, f"{self.name} {i}") for i in range(offset, end)], total=self.total_hint)


@pytest.fixture
def make(qapp):
    ThemeManager.install(qapp)
    models, sources = [], []

    def build(source, page_size=10):
        sources.append(source)
        model = LazyListModel(source, page_size=page_size)
        models.append(model)
        return model

    yield build
    for source in sources:
        source.release()


def fetch(model, qtbot):
    model.fetchMore()
    qtbot.waitUntil(lambda: not model.is_loading())


def titles(model):
    return [model.item(row).title for row in range(model.loaded_count())]


# ---- CancelToken ----

def test_token():
    token = CancelToken()
    assert not token.cancelled and not token.wait(0)
    token.cancel()
    assert token.cancelled and token.wait(10)


# ---- fetching ----

def test_fetches_on_another_thread(make, qtbot):
    source = Source()
    fetch(make(source), qtbot)
    assert source.threads and threading.main_thread() not in source.threads


def test_fetch_more_returns_before_the_provider_does(make, qtbot):
    source = Source(gated=True)
    model = make(source)
    model.fetchMore()
    assert model.is_loading() and model.rowCount() == 0
    source.release()
    qtbot.waitUntil(lambda: model.rowCount() == 10)


def test_a_second_fetch_more_does_not_start_a_second_request(make, qtbot):
    source = Source(gated=True)
    model = make(source)
    for _ in range(5):
        model.fetchMore()
    source.release()
    qtbot.waitUntil(lambda: not model.is_loading())
    assert source.calls == [(0, 10)]


def test_pages_until_a_short_page(make, qtbot):
    source = Source(count=25)
    model = make(source)
    while model.canFetchMore():
        fetch(model, qtbot)
    assert source.calls == [(0, 10), (10, 10), (20, 10)] and model.rowCount() == 25


def test_stops_at_a_known_total_without_an_extra_request(make, qtbot):
    source = Source(count=20, total=20)
    model = make(source)
    while model.canFetchMore():
        fetch(model, qtbot)
    assert source.calls == [(0, 10), (10, 10)]


def test_empty_result(make, qtbot):
    model = make(Source(count=0))
    fetch(model, qtbot)
    assert model.rowCount() == 0 and not model.canFetchMore()


def test_loading_signal_fires_once_each_way(make, qtbot):
    model = make(Source())
    seen = []
    model.loading_changed.connect(seen.append)
    fetch(model, qtbot)
    assert seen == [True, False]


def test_model_tester(make, qtbot):
    model = make(Source(count=25))
    tester = QAbstractItemModelTester(model, QAbstractItemModelTester.FailureReportingMode.Fatal)
    while model.canFetchMore():
        fetch(model, qtbot)
    model.set_provider(Source("other", count=5))
    fetch(model, qtbot)
    assert tester.model() is model


# ---- a new query while the old one is running ----

def test_changing_provider_cancels_the_running_request(make, qtbot):
    old = Source("old", gated=True)
    model = make(old)
    model.fetchMore()
    qtbot.waitUntil(lambda: bool(old.tokens))
    model.set_provider(Source("new"))
    assert old.tokens[0].cancelled


def test_a_late_result_from_the_old_provider_is_dropped(make, qtbot):
    old = Source("old", gated=True, cooperative=False)
    model = make(old)
    model.fetchMore()
    qtbot.waitUntil(lambda: bool(old.calls))
    model.set_provider(Source("new", count=3))
    fetch(model, qtbot)
    assert titles(model) == ["new 0", "new 1", "new 2"]
    old.release()
    qtbot.wait(150)
    assert titles(model) == ["new 0", "new 1", "new 2"]


def test_a_provider_that_ignores_cancellation_does_not_hold_up_the_next(make, qtbot):
    old = Source("old", gated=True, cooperative=False)
    model = make(old)
    model.fetchMore()
    qtbot.waitUntil(lambda: bool(old.calls))
    model.set_provider(Source("new", count=3))
    fetch(model, qtbot)
    assert model.rowCount() == 3 and not old.gate.is_set()


def test_only_two_requests_run_and_only_the_newest_waiting_query_is_fetched(make, qtbot):
    first = Source("a", gated=True, cooperative=False)
    second = Source("b", gated=True, cooperative=False)
    skipped, last = Source("c", count=3), Source("d", count=3)
    model = make(first)
    model.fetchMore()
    qtbot.waitUntil(lambda: bool(first.calls))
    model.set_provider(second)
    model.fetchMore()
    qtbot.waitUntil(lambda: bool(second.calls))
    for source in (skipped, last):
        model.set_provider(source)
        model.fetchMore()
    qtbot.wait(100)
    assert not skipped.calls and not last.calls and model.is_loading()
    first.release()
    qtbot.waitUntil(lambda: titles(model) == ["d 0", "d 1", "d 2"])
    assert not skipped.calls
    second.release()


def test_removing_the_provider_stops_loading(make, qtbot):
    source = Source(gated=True)
    model = make(source)
    model.fetchMore()
    model.set_provider(None)
    assert not model.is_loading() and not model.canFetchMore()


# ---- failures ----

def test_failure_is_reported_once_and_stops_fetching(make, qtbot):
    source = Source()
    source.error = OSError("disk unplugged")
    model = make(source)
    failures = []
    model.load_failed.connect(failures.append)
    fetch(model, qtbot)
    qtbot.wait(80)
    assert failures == [source.error] and model.error() is source.error and not model.canFetchMore()


def test_failure_keeps_loaded_rows_and_retry_asks_for_the_same_page(make, qtbot):
    source = Source(count=25)
    model = make(source)
    fetch(model, qtbot)
    source.error = OSError("disk unplugged")
    fetch(model, qtbot)
    assert model.rowCount() == 10
    source.error = None
    model.retry()
    qtbot.waitUntil(lambda: model.rowCount() == 20)
    assert source.calls == [(0, 10), (10, 10), (10, 10)] and model.error() is None


def test_retry_without_an_error_does_nothing(make, qtbot):
    source = Source()
    model = make(source)
    model.retry()
    qtbot.wait(50)
    assert not source.calls


def test_a_new_provider_clears_the_error(make, qtbot):
    source = Source()
    source.error = OSError()
    model = make(source)
    fetch(model, qtbot)
    model.set_provider(Source("new"))
    assert model.error() is None and model.canFetchMore()


def test_a_provider_that_returns_the_wrong_type_fails_clearly(make, qtbot):
    class Wrong:
        def fetch_page(self, offset, limit, cancel):
            return [ListItem(1, "one")]

    model = make(Source())
    model.set_provider(Wrong())
    fetch(model, qtbot)
    assert isinstance(model.error(), TypeError) and "PageResult" in str(model.error())


# ---- the view ----

@pytest.fixture
def show(qapp, qtbot):
    ThemeManager.install(qapp)
    views = []

    def build(source):
        view = VirtualList(source, page_size=50)
        qtbot.addWidget(view)
        views.append(view)
        view.resize(320, 240)
        view.show()
        return view

    return build


def test_view_loads_when_shown(show, qtbot):
    view = show(Source(count=500))
    qtbot.waitUntil(lambda: view.list_model().loaded_count() >= 50)


def test_view_loads_more_when_scrolled_to_the_end(show, qtbot):
    view = show(Source(count=500))
    model = view.list_model()
    qtbot.waitUntil(lambda: model.loaded_count() >= 50 and not model.is_loading())
    before = model.loaded_count()

    def scrolled():
        bar = view.verticalScrollBar()
        bar.setValue(bar.maximum())
        return model.loaded_count() > before

    qtbot.waitUntil(scrolled)


def test_view_forwards_state(show, qtbot):
    source = Source(gated=True)
    view = show(source)
    failures = []
    view.load_failed.connect(failures.append)
    qtbot.waitUntil(view.is_loading)
    source.error = OSError("no")
    source.release()
    qtbot.waitUntil(lambda: bool(failures))
    assert view.error() is source.error
    source.error = None
    view.retry()
    qtbot.waitUntil(lambda: view.list_model().loaded_count() > 0)


def test_destroying_the_view_cancels_its_request(qapp, qtbot):
    import shiboken6
    ThemeManager.install(qapp)
    source = Source(gated=True)
    view = VirtualList(source)
    view.show()
    qtbot.waitUntil(lambda: bool(source.tokens))
    shiboken6.delete(view)
    assert source.tokens[0].cancelled


def test_synchronous_providers_are_unchanged(qapp):
    ThemeManager.install(qapp)
    model = LazyListModel(SequenceProvider([ListItem(i, str(i)) for i in range(30)]), page_size=10)
    model.fetchMore()
    assert model.rowCount() == 10 and not model.is_loading() and model.error() is None
