import time

from PySide6.QtCore import QModelIndex, Qt
from PySide6.QtTest import QAbstractItemModelTester
from PySide6.QtWidgets import QWidget

from vgforma_ui import LazyListModel, ListItem, SequenceProvider, VirtualList
from vgforma_ui.data.list_view import IdRole


class CountingProvider:
    """100k synthetic rows generated on demand; records every fetch."""

    def __init__(self, count=100_000, known_total=True):
        self.count = count
        self.known_total = known_total
        self.calls = []

    def total(self):
        return self.count if self.known_total else None

    def fetch(self, offset, limit):
        self.calls.append((offset, limit))
        end = min(offset + limit, self.count)
        return [ListItem(i, f"Design {i}", f"sub {i}") for i in range(offset, end)]


def test_model_passes_qt_model_tester():
    model = LazyListModel(CountingProvider(1000), page_size=100)
    QAbstractItemModelTester(model, QAbstractItemModelTester.FailureReportingMode.Fatal)
    while model.canFetchMore(QModelIndex()):
        model.fetchMore(QModelIndex())
    assert model.rowCount() == 1000


def test_lazy_paging_with_known_total():
    provider = CountingProvider(450)
    model = LazyListModel(provider, page_size=200)
    assert model.rowCount() == 0
    model.fetchMore(QModelIndex())
    assert model.rowCount() == 200
    model.fetchMore(QModelIndex())
    model.fetchMore(QModelIndex())
    assert model.rowCount() == 450
    assert not model.canFetchMore(QModelIndex())
    assert provider.calls == [(0, 200), (200, 200), (400, 50)]


def test_unknown_total_stops_on_short_page():
    provider = CountingProvider(250, known_total=False)
    model = LazyListModel(provider, page_size=100)
    while model.canFetchMore(QModelIndex()):
        model.fetchMore(QModelIndex())
    assert model.rowCount() == 250
    assert provider.calls[-1] == (200, 100)


def test_empty_provider():
    model = LazyListModel(SequenceProvider([]))
    model.fetchMore(QModelIndex())
    assert model.rowCount() == 0
    assert not model.canFetchMore(QModelIndex())


def test_roles_and_stable_ids():
    model = LazyListModel(SequenceProvider([ListItem("a-1", "Alpha", "first"), ListItem("b-2", "Beta")]))
    model.fetchMore(QModelIndex())
    idx = model.index(1)
    assert idx.data(Qt.ItemDataRole.DisplayRole) == "Beta"
    assert idx.data(IdRole) == "b-2"


def test_view_loads_only_visible_pages_and_makes_no_row_widgets(qtbot):
    provider = CountingProvider(100_000)
    view = VirtualList(provider)
    qtbot.addWidget(view)
    view.resize(400, 500)
    view.show()
    qtbot.waitUntil(lambda: view.list_model().loaded_count() > 0)
    assert view.list_model().loaded_count() <= 400  # a page or two, not 100k
    assert view.findChildren(QWidget, options=Qt.FindChildOption.FindDirectChildrenOnly).__len__() < 10

    start = time.perf_counter()
    for _ in range(5):
        view.verticalScrollBar().setValue(view.verticalScrollBar().maximum())
        qtbot.wait(1)
    elapsed = time.perf_counter() - start
    assert view.list_model().loaded_count() < 100_000
    assert elapsed < 2.0
    view.grab()


def test_activation_emits_item(qtbot):
    view = VirtualList(SequenceProvider([ListItem(7, "Seven")]))
    qtbot.addWidget(view)
    view.show()
    qtbot.waitUntil(lambda: view.list_model().loaded_count() == 1)
    got = []
    view.item_activated.connect(got.append)
    view.activated.emit(view.list_model().index(0))
    assert got and got[0].id == 7


def test_sorted_filtered_proxy_uses_visible_items(qtbot):
    from PySide6.QtCore import QItemSelectionModel, QSortFilterProxyModel

    rows = [ListItem(1, "Z"), ListItem(2, "A"), ListItem(3, "B")]
    view = VirtualList(SequenceProvider(rows), multi_select=True)
    qtbot.addWidget(view)
    view.list_model().fetchMore()
    filtered = QSortFilterProxyModel(view)
    filtered.setSourceModel(view.list_model())
    filtered.setFilterRegularExpression("[AB]")
    ordered = QSortFilterProxyModel(view)
    ordered.setSourceModel(filtered)
    ordered.sort(0)
    view.setModel(ordered)
    view.setCurrentIndex(ordered.index(0, 0))
    assert view.current_item() == rows[1]
    view.selectionModel().select(ordered.index(1, 0), QItemSelectionModel.SelectionFlag.Select)
    assert view.selected_items() == rows[1:]
    got = []
    view.item_activated.connect(got.append)
    view.activated.emit(view.currentIndex())
    view.activated.emit(QModelIndex())
    assert got == [rows[1]]
