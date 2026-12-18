"""Tests for DataGrid (5.7), TreeView (5.8), and AutoSuggestBox (4.5)."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication

from vgforma_ui import AutoSuggestBox, ColumnDef, DataGrid, ThemeManager, TreeNode, TreeView


def test_data_grid_sort_edit_and_copy(qapp, qtbot):
    ThemeManager.install(qapp)
    grid = DataGrid([
        ColumnDef("name", "Name", editable=True),
        ColumnDef("count", "Count", align="right"),
    ])
    qtbot.addWidget(grid)
    grid.set_rows([
        {"name": "Bangles", "count": 5},
        {"name": "Anklets", "count": 12},
    ])
    grid.show()

    edited = []
    grid.cell_edited.connect(lambda r, k, v: edited.append((r, k, v)))

    # Sort ascending by Name
    grid.sortByColumn(0, Qt.SortOrder.AscendingOrder)
    assert grid.model().index(0, 0).data() == "Anklets"

    # Edit via model
    idx = grid.model().index(0, 0)
    assert grid.model().setData(idx, "Bracelets", Qt.ItemDataRole.EditRole)
    assert edited and edited[0][1:] == ("name", "Bracelets")

    # Dynamic sort moves "Bracelets" after "Bangles" (row 1).
    grid.selectRow(1)
    copied = grid.copy_selection()
    assert "Bracelets\t12" in copied
    assert QGuiApplication.clipboard().text() == copied


def test_tree_view_lazy_load_and_checkboxes(qapp, qtbot):
    ThemeManager.install(qapp)
    loads = []

    def load_children(node: TreeNode) -> list[TreeNode]:
        loads.append(node.key)
        return [TreeNode("gold", "Gold", checkable=True, checked=False)]

    tree = TreeView()
    qtbot.addWidget(tree)
    tree.set_nodes([
        TreeNode("rings", "Rings", icon="folder", checkable=True, checked=True, lazy_loader=load_children),
    ])
    tree.show()

    checked_events = []
    tree.checked_changed.connect(lambda k, c: checked_events.append((k, c)))

    root_idx = tree.model().index(0, 0)
    tree.expand(root_idx)
    assert loads == ["rings"]
    assert tree.model().rowCount(root_idx) == 1
    assert tree.model().index(0, 0, root_idx).data() == "Gold"

    # Expanding a second time does not reload.
    tree.collapse(root_idx)
    tree.expand(root_idx)
    assert loads == ["rings"]

    child_item = tree._model.itemFromIndex(tree.model().index(0, 0, root_idx))
    child_item.setCheckState(Qt.CheckState.Checked)
    assert ("gold", True) in checked_events


def test_auto_suggest_box_drops_stale_results_and_picks_on_enter(qapp, qtbot):
    ThemeManager.install(qapp)
    box = AutoSuggestBox(placeholder="Search tags...")
    qtbot.addWidget(box)
    box.show()

    chosen = []
    box.suggestion_chosen.connect(chosen.append)

    box._on_text_edited("ri")
    req_old = box.current_request_id()
    box._on_text_edited("rin")
    req_new = box.current_request_id()

    # Stale response is dropped.
    assert not box.set_suggestions(["ribbon"], request_id=req_old)
    assert box.set_suggestions(["ring", "ring-band"], request_id=req_new)
    assert box._popup.isVisible()

    qtbot.keyClick(box, Qt.Key.Key_Down)
    qtbot.keyClick(box, Qt.Key.Key_Return)
    assert chosen == ["ring-band"]
    assert box.text() == "ring-band"
    assert not box._popup.isVisible()
