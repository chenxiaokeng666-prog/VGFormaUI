"""TabView: document tabs with close, reorder and optional add button."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QHBoxLayout, QStackedWidget, QTabBar, QVBoxLayout, QWidget

from vgforma_ui.components._base import set_props, themed
from vgforma_ui.components.icons import IconButton, themed_icon
from vgforma_ui.components.text import Separator
from vgforma_ui.theme.tokens import ThemeSnapshot


class TabView(QWidget):
    """Document tab strip paired with a page stack, keyed by stable strings.

        tabs = TabView(addable=True)
        tabs.add_tab("search", "Search", search_page, closable=False)
        tabs.tab_changed.connect(on_tab)
    """

    tab_changed = Signal(str)
    tab_closed = Signal(str)
    add_requested = Signal()

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        addable: bool = False,
        movable: bool = True,
    ) -> None:
        super().__init__(parent)
        set_props(self, vgf="tab-view")
        self._pages: dict[str, QWidget] = {}
        self._bar = QTabBar(self)
        self._bar.setExpanding(False)
        self._bar.setDrawBase(False)
        self._bar.setMovable(movable)
        self._bar.setTabsClosable(True)
        self._bar.setUsesScrollButtons(True)
        self._bar.currentChanged.connect(self._on_current_changed)
        self._bar.tabCloseRequested.connect(self._on_close_requested)

        self._stack = QStackedWidget(self)
        self._add_btn = IconButton("add", self.tr("New tab"), self) if addable else None
        if self._add_btn is not None:
            self._add_btn.clicked.connect(self.add_requested)

        strip = QHBoxLayout()
        strip.setContentsMargins(0, 0, 0, 0)
        strip.setSpacing(4)
        strip.addWidget(self._bar, 1)
        if self._add_btn is not None:
            strip.addWidget(self._add_btn, 0, Qt.AlignmentFlag.AlignVCenter)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addLayout(strip)
        outer.addWidget(Separator(parent=self))
        outer.addWidget(self._stack, 1)
        self._apply_theme(themed(self))

    def tab_keys(self) -> list[str]:
        return [str(self._bar.tabData(i)) for i in range(self._bar.count())]

    def current_key(self) -> str | None:
        idx = self._bar.currentIndex()
        if idx < 0:
            return None
        return str(self._bar.tabData(idx))

    def set_current_key(self, key: str) -> None:
        idx = self._index_of(key)
        if idx < 0:
            raise KeyError(key)
        self._bar.setCurrentIndex(idx)

    def add_tab(
        self,
        key: str,
        title: str,
        page: QWidget,
        *,
        icon: str | QIcon | None = None,
        closable: bool = True,
    ) -> int:
        if not key.strip() or key in self._pages or not title.strip():
            raise ValueError("Each tab requires a unique non-empty key and title")
        self._pages[key] = page
        self._stack.addWidget(page)
        if isinstance(icon, str):
            idx = self._bar.addTab(themed_icon(icon), title)
        elif isinstance(icon, QIcon):
            idx = self._bar.addTab(icon, title)
        else:
            idx = self._bar.addTab(title)
        self._bar.setTabData(idx, key)
        if not closable:
            self._bar.setTabButton(idx, QTabBar.ButtonPosition.RightSide, None)
            self._bar.setTabButton(idx, QTabBar.ButtonPosition.LeftSide, None)
        if self._bar.count() == 1:
            self._bar.setCurrentIndex(0)
            self._stack.setCurrentWidget(page)
        return idx

    def remove_tab(self, key: str) -> None:
        idx = self._index_of(key)
        if idx < 0:
            raise KeyError(key)
        page = self._pages.pop(key)
        self._bar.removeTab(idx)
        self._stack.removeWidget(page)
        page.deleteLater()

    def set_tab_title(self, key: str, title: str) -> None:
        idx = self._index_of(key)
        if idx < 0:
            raise KeyError(key)
        if not title.strip():
            raise ValueError("Tab title cannot be empty")
        self._bar.setTabText(idx, title)

    def _index_of(self, key: str) -> int:
        for i in range(self._bar.count()):
            if self._bar.tabData(i) == key:
                return i
        return -1

    def _on_current_changed(self, index: int) -> None:
        if index < 0:
            return
        key = str(self._bar.tabData(index))
        page = self._pages.get(key)
        if page is not None:
            self._stack.setCurrentWidget(page)
        self.tab_changed.emit(key)

    def _on_close_requested(self, index: int) -> None:
        if index < 0:
            return
        key = str(self._bar.tabData(index))
        self.remove_tab(key)
        self.tab_closed.emit(key)

    def _apply_theme(self, _theme: ThemeSnapshot) -> None:
        self.update()
