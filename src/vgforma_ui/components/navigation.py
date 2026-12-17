"""A page stack with stable route keys, collapsible navigation and pinned footer items."""
from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QButtonGroup, QScrollArea, QSizePolicy, QStackedWidget, QToolButton, QVBoxLayout, QWidget

from vgforma_ui.components._base import mark_scrollbars, set_props, themed
from vgforma_ui.components.icons import IconButton, themed_icon
from vgforma_ui.components.text import Text
from vgforma_ui.layouts.boxes import Column, Row
from vgforma_ui.theme.tokens import ThemeSnapshot


class NavigationView(QWidget):
    """Own the pages once added. Route keys stay independent of labels and ordering."""

    route_changed = Signal(str)
    compact_changed = Signal(bool)

    def __init__(self, parent: QWidget | None = None, *, title: str = "") -> None:
        super().__init__(parent)
        set_props(self, vgf="navigation")
        self.stack = QStackedWidget()
        self._keys: list[str] = []
        self._group = QButtonGroup(self)
        self._labels: list[QWidget] = []
        self._compact = False
        self.toggle = IconButton("menu", self.tr("Collapse navigation"))
        self.toggle.defaultAction().setCheckable(True)
        self.toggle.toggled.connect(self.set_compact)
        self._links = Column(gap=1)
        self._links.box().setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll = QScrollArea()
        set_props(scroll, vgf="navigation-scroll")
        mark_scrollbars(scroll)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(self._links)
        scroll.viewport().setAutoFillBackground(False)
        self._links.setAutoFillBackground(False)
        brand = Text(title, variant="heading")
        set_props(brand, vgf_navigation_label="title")
        self._labels.append(brand)
        self._header = Row(self.toggle, brand, align="center")
        self._sidebar = Column(self._header, gap=2)
        set_props(self._sidebar, vgf="navigation-sidebar")
        self._sidebar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self._sidebar.add(scroll, 1)
        self._body = Row(self._sidebar, gap=6)
        self._body.add(self.stack, 1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._body)
        self._group.idClicked.connect(self.stack.setCurrentIndex)
        self.stack.currentChanged.connect(self._changed)
        self._apply_theme(themed(self))

    def add_section(self, title: str) -> None:
        label = Text(title, variant="caption")
        set_props(label, vgf_navigation_label="section")
        self._links.add(label)
        self._labels.append(label)
        label.setVisible(not self._compact)

    def add_page(self, key: str, label: str, page: QWidget, *, icon: str | QIcon, footer: bool = False) -> None:
        if not key.strip() or key in self._keys or not label.strip() or self.stack.indexOf(page) >= 0:
            raise ValueError("Each page requires a unique key, visible label and distinct widget")
        image = themed_icon(icon, role="navigation_view.icon") if isinstance(icon, str) else icon
        if image.isNull():
            raise ValueError("A navigation page requires an icon")
        button = QToolButton()
        set_props(button, vgf="route")
        button.setToolButtonStyle(self._button_style())
        button.setText("\u2002" + label)
        button.setAccessibleName(label)
        button.setToolTip(label)
        button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        button.setIcon(image)
        button.setCheckable(True)
        self._group.addButton(button, len(self._keys))
        self._keys.append(key)
        (self._sidebar if footer else self._links).add(button)
        self._size_button(button)
        self.stack.addWidget(page)

    def add_footer(self, widget: QWidget) -> None:
        """Place an expanded-only group below pinned routes."""
        wrapper = Column(widget)
        self._sidebar.add(wrapper)
        self._labels.append(wrapper)
        wrapper.setVisible(not self._compact)

    def current_route(self) -> str | None:
        index = self.stack.currentIndex()
        return self._keys[index] if index >= 0 else None

    def navigate(self, key: str) -> None:
        if key not in self._keys:
            raise KeyError(key)
        self.stack.setCurrentIndex(self._keys.index(key))

    def _changed(self, index: int) -> None:
        if index >= 0:
            self._group.button(index).setChecked(True)
            self.route_changed.emit(self._keys[index])

    def is_compact(self) -> bool:
        return self._compact

    def set_compact(self, compact: bool) -> None:
        if compact == self._compact:
            return
        self._compact = compact
        self.toggle.defaultAction().setChecked(compact)
        label = self.tr("Expand navigation") if compact else self.tr("Collapse navigation")
        self.toggle.setAccessibleName(label)
        self.toggle.defaultAction().setToolTip(label)
        for item in self._labels:
            item.setVisible(not compact)
        for button in self._group.buttons():
            button.setToolButtonStyle(self._button_style())
        self._resize_sidebar()
        self.compact_changed.emit(compact)

    def _button_style(self) -> Qt.ToolButtonStyle:
        if self._compact:
            return Qt.ToolButtonStyle.ToolButtonIconOnly
        return Qt.ToolButtonStyle.ToolButtonTextBesideIcon

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        self._tokens = theme.control("navigation_view")
        self._body.box().setSpacing(self._tokens.metric("layout_gap"))
        self._sidebar.box().setSpacing(self._tokens.metric("sidebar_gap"))
        self._header.box().setSpacing(self._tokens.metric("header_gap"))
        self._links.box().setSpacing(self._tokens.metric("route_gap"))
        self._resize_sidebar()
        for button in self._group.buttons():
            self._size_button(button)

    def _resize_sidebar(self) -> None:
        self._sidebar.setFixedWidth(self._tokens.metric("compact_width" if self._compact else "sidebar_width"))

    def _size_button(self, button: QToolButton) -> None:
        button.setMinimumHeight(self._tokens.metric("route_height"))
        size = self._tokens.metric("route_icon_size")
        button.setIconSize(QSize(size, size))
        button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
