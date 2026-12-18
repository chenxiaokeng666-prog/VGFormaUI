"""Menu: a QMenu with the library's surface, rows and icons."""
from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, QRectF, Qt
from PySide6.QtGui import QAction, QIcon, QKeySequence, QPainter, QPaintEvent, QShowEvent
from PySide6.QtWidgets import QAbstractScrollArea, QMenu, QStyle, QWidget

from vgforma_ui.components._base import set_props, themed
from vgforma_ui.components._popup import paint_surface
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.components.icons import themed_icon
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot


def _resolve_icon(icon: str | QIcon | None) -> QIcon | None:
    return themed_icon(icon, role="menu.icon") if isinstance(icon, str) else icon


@styleable
class Menu(QMenu):
    """A themed menu. All QMenu methods, QAction state and keyboard behaviour work unchanged.

        menu = Menu(parent=button)
        menu.add_item("Open", icon="folder-open", shortcut="Ctrl+O")
        button.setMenu(menu)

    Use :meth:`attach_to` to make it a widget's context menu.
    """

    def __init__(self, title: str = "", parent: QWidget | None = None) -> None:
        super().__init__(title, parent)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.FramelessWindowHint
                            | Qt.WindowType.NoDropShadowWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        set_props(self, vgf="menu")
        self._apply_theme(themed(self))

    def add_item(
        self, text: str, *, icon: str | QIcon | None = None, shortcut: str | QKeySequence | None = None,
        checkable: bool = False, checked: bool = False, enabled: bool = True,
    ) -> QAction:
        """Append a command and return its QAction. Connect to ``triggered`` to run it."""
        if not text.strip():
            raise ValueError("A menu item requires text")
        if checked and not checkable:
            raise ValueError("checked requires checkable")
        image = _resolve_icon(icon)
        action = QAction(text, self)
        if image is not None:
            action.setIcon(image)
        if isinstance(icon, str):
            action.setProperty("_vgf_icon_name", icon)
        if shortcut is not None:
            action.setShortcut(QKeySequence(shortcut))
        action.setCheckable(checkable)
        action.setChecked(checked)
        action.setEnabled(enabled)
        self.addAction(action)
        return action

    def add_submenu(self, title: str, *, icon: str | QIcon | None = None) -> Menu:
        """Append a submenu of the same kind and return it."""
        if not title.strip():
            raise ValueError("A submenu requires a title")
        image = _resolve_icon(icon)
        menu = Menu(title, self)
        if image is not None:
            menu.setIcon(image)
        if isinstance(icon, str):
            menu.menuAction().setProperty("_vgf_icon_name", icon)
        self.addMenu(menu)
        return menu

    def attach_to(self, widget: QWidget) -> None:
        """Open this menu as ``widget``'s context menu (right click, the Menu key or Shift+F10)."""
        widget.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        widget.customContextMenuRequested.connect(self._open_context)

    def _open_context(self, position: QPoint) -> None:
        widget = self.sender()
        if isinstance(widget, QAbstractScrollArea):
            widget = widget.viewport()
        if isinstance(widget, QWidget):
            self.popup(widget.mapToGlobal(position))

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        self.update()

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        # Qt placed the window; move it so the visible surface, not the shadow, sits at that spot.
        margin = control_tokens(self, "menu").metric("shadow_size")
        parent = self.parentWidget()
        steps = 2 if isinstance(parent, QMenu) and parent.isVisible() else 1
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        self.move(self.x() + margin * steps * (1 if rtl else -1), self.y() - margin)

    def paintEvent(self, event: QPaintEvent) -> None:
        t = control_tokens(self, "menu")
        direction = self.layoutDirection()
        rtl = direction == Qt.LayoutDirection.RightToLeft
        pad, size, gap = t.metric("item_padding"), t.metric("icon_size"), t.metric("gap")
        with QPainter(self) as painter:
            paint_surface(painter, QRectF(self.rect()), t)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            for action in self.actions():
                row = self.actionGeometry(action)
                if not action.isVisible() or row.isEmpty():
                    continue
                if action.isSeparator():
                    thickness = t.metric("separator_width")
                    line = QRectF(row.x() + pad, row.center().y(), row.width() - 2 * pad, thickness)
                    painter.fillRect(line, to_qcolor(t.color("separator")))
                    continue
                enabled = action.isEnabled()
                current = enabled and action is self.activeAction()
                if current:
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(to_qcolor(t.color("hover")))
                    painter.drawRoundedRect(QRectF(row), t.metric("item_radius"), t.metric("item_radius"))
                ink = "disabled_foreground" if not enabled else "hover_foreground" if current else "foreground"
                mode = QIcon.Mode.Normal if enabled else QIcon.Mode.Disabled

                def place(x: int, width: int, row: QRect = row) -> QRect:
                    return QStyle.visualRect(direction, row, QRect(row.x() + x, row.y(), width, row.height()))

                gutter = place(pad, size)
                gutter.setTop(row.y() + (row.height() - size) // 2)
                gutter.setHeight(size)
                if action.isCheckable() and action.isChecked():
                    mark = themed_icon("check", role=t.color("check" if enabled else "disabled_foreground"))
                    mark.paint(painter, gutter)
                elif name := action.property("_vgf_icon_name"):
                    if not enabled:
                        icon_role = t.color("disabled_foreground")
                    elif current:
                        icon_role = t.color("hover_foreground")
                    elif t.color("foreground") != current_theme().control("menu").color("foreground"):
                        icon_role = t.color("foreground")
                    else:
                        icon_role = t.color("icon")
                    themed_icon(name, role=icon_role).paint(painter, gutter)
                elif not action.icon().isNull():
                    action.icon().paint(painter, gutter, Qt.AlignmentFlag.AlignCenter, mode)

                label, _, shortcut = action.text().partition("\t")
                if not shortcut:
                    shortcut = action.shortcut().toString(QKeySequence.SequenceFormat.NativeText)
                side = pad + size + gap
                painter.setPen(to_qcolor(t.color(ink)))
                leading = QStyle.visualAlignment(direction, Qt.AlignmentFlag.AlignLeft)
                painter.drawText(place(side, row.width() - 2 * side),
                                 int(leading | Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextShowMnemonic), label)
                if action.menu() is not None:
                    chevron = place(row.width() - pad - size, size)
                    chevron.setTop(gutter.top())
                    chevron.setHeight(size)
                    role = t.color("disabled_foreground" if not enabled else "hover_foreground" if current
                                   else "shortcut")
                    themed_icon("chevron-right", role=role, rtl=rtl).paint(painter, chevron)
                elif shortcut:
                    if enabled and not current:
                        painter.setPen(to_qcolor(t.color("shortcut")))
                    trailing = QStyle.visualAlignment(direction, Qt.AlignmentFlag.AlignRight)
                    painter.drawText(place(side, row.width() - side - pad),
                                     int(trailing | Qt.AlignmentFlag.AlignVCenter), shortcut)
