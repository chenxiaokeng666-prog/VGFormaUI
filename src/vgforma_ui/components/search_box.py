"""SearchBox: a search field with room for a mode chip, icon actions and a Search button."""
from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QIcon, QKeyEvent, QPainter, QPaintEvent, QPalette, QResizeEvent
from PySide6.QtWidgets import QLineEdit, QMenu, QWidget

from vgforma_ui.components._base import check_choice, repolish, set_props, themed
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.components.button import Button
from vgforma_ui.components.icons import IconButton, themed_icon
from vgforma_ui.components.tooltip import Tooltip
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import SIZES, ThemeSnapshot


@styleable
class SearchBox(QLineEdit):
    """A search field.

        box = SearchBox("Search photos", size="lg", action="Search")
        box.query_changed.connect(filter_list)        # as the user types, debounced
        box.search_requested.connect(run_search)      # Enter or the Search button

    All QLineEdit methods and signals work unchanged. ``query_changed`` carries the trimmed text once it has stopped
    changing for ``debounce_ms``; ``search_requested`` fires only when the user asks for a search.
    """

    query_changed = Signal(str)
    search_requested = Signal(str)
    chip_clicked = Signal()

    def __init__(
        self,
        label: str,
        parent: QWidget | None = None,
        *,
        placeholder: str = "",
        size: str = "md",
        debounce_ms: int = 300,
        action: str = "",
    ) -> None:
        if not label.strip():
            raise ValueError("label must not be empty: it is the field's accessible name")
        check_choice("size", size, SIZES)
        _check_debounce(debounce_ms)
        super().__init__(parent)
        self._size = size
        self._query = ""
        self._chip: Button | None = None
        self._chip_menu: QMenu | None = None
        self._action: Button | None = None
        self._icon_actions: list[IconButton] = []
        set_props(self, vgf="search", vgf_size=size)
        self.setAccessibleName(label)
        self.setPlaceholderText(placeholder or label)

        self._clear = IconButton("close", self.tr("Clear search"), self)
        self._clear.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._clear.setCursor(Qt.CursorShape.ArrowCursor)
        self._clear.defaultAction().triggered.connect(self._clear_by_user)
        Tooltip(self._clear, self.tr("Clear search"))
        self._clear.hide()

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(debounce_ms)
        self._timer.timeout.connect(self._settle)
        self.textChanged.connect(self._text_changed)
        self.returnPressed.connect(self._request)
        if action:
            self.set_action_text(action)
        self._apply_theme(themed(self))

    # ---- query --------------------------------------------------------------------------------------------------
    def query(self) -> str:
        """The settled query: the trimmed text as of the last ``query_changed``."""
        return self._query

    def flush(self) -> None:
        """Settle the query now instead of waiting for the debounce."""
        self._timer.stop()
        self._settle()

    def debounce_ms(self) -> int:
        return self._timer.interval()

    def set_debounce_ms(self, value: int) -> None:
        self._timer.setInterval(_check_debounce(value))

    def _text_changed(self, text: str) -> None:
        self._sync_clear()
        if not text.strip() or self._timer.interval() == 0:
            self.flush()
        else:
            self._timer.start()

    def _settle(self) -> None:
        query = self.text().strip()
        if query != self._query:
            self._query = query
            self.query_changed.emit(query)

    def _request(self) -> None:
        self.flush()
        if self._query:
            self.search_requested.emit(self._query)
        else:
            self.setFocus()

    def _clear_by_user(self) -> None:
        self.clear()
        self.setFocus()

    # ---- parts --------------------------------------------------------------------------------------------------
    def action_text(self) -> str:
        return self._action.text() if self._action is not None else ""

    def set_action_text(self, text: str) -> None:
        """Show a primary button at the end of the field. ``""`` removes it."""
        if not text:
            if self._action is not None:
                self._drop(self._action)
                self._action = None
        elif self._action is None:
            btn_size = "md" if self._size == "lg" else "sm"
            self._action = Button(text, self, size=btn_size, shape="pill")
            self._action.setAutoDefault(False)
            self._action.clicked.connect(self._request)
            self._action.show()
        else:
            self._action.setText(text)
        self._arrange()

    def chip_text(self) -> str:
        return self._chip.text() if self._chip is not None else ""

    def set_chip(self, text: str, menu: QMenu | None = None) -> None:
        """Show a chip inside the field, such as the search mode. With ``menu``, clicking it opens the menu.
        ``""`` removes the chip."""
        self._chip_menu = menu if text else None
        if not text:
            if self._chip is not None:
                self._drop(self._chip)
                self._chip = None
        elif self._chip is None:
            btn_size = "md" if self._size == "lg" else "sm"
            self._chip = Button(text, self, variant="soft", size=btn_size, shape="pill")
            self._chip.setAutoDefault(False)
            self._chip.clicked.connect(self._chip_pressed)
            self._chip.show()
        else:
            self._chip.setText(text)
        if self._chip is not None:
            icon = themed_icon("chevron-down", role="button:soft::normal") if menu is not None else QIcon()
            self._chip.setIcon(icon)
            self._chip.setIconSize(QSize(12, 12))
            self._chip.setLayoutDirection(self._opposite_direction() if menu is not None else self.layoutDirection())
        self._arrange()

    def add_icon_action(self, icon: str, accessible_name: str) -> IconButton:
        """Add an icon button inside the field, such as "Search by photo". Connect to its ``clicked``."""
        button = IconButton(icon, accessible_name, self)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        Tooltip(button, accessible_name)
        button.show()
        self._icon_actions.append(button)
        self._arrange()
        return button

    def _chip_pressed(self) -> None:
        self.chip_clicked.emit()
        menu, chip = self._chip_menu, self._chip
        if menu is not None and chip is not None:
            menu.popup(chip.mapToGlobal(QPoint(0, chip.height())))

    def _opposite_direction(self) -> Qt.LayoutDirection:
        # A QPushButton draws its icon before the label. Reversing the chip puts the chevron after it.
        if self.layoutDirection() == Qt.LayoutDirection.RightToLeft:
            return Qt.LayoutDirection.LeftToRight
        return Qt.LayoutDirection.RightToLeft

    @staticmethod
    def _drop(widget: QWidget) -> None:
        widget.hide()
        widget.setParent(None)
        widget.deleteLater()

    # ---- size and placement -------------------------------------------------------------------------------------
    def control_size(self) -> str:
        return self._size

    def set_control_size(self, value: str) -> None:
        self._size = check_choice("size", value, SIZES)
        if set_props(self, vgf_size=value):
            repolish(self)
        self._apply_theme(current_theme())

    def _trailing(self) -> list[QWidget]:
        """Parts after the clear button, in reading order."""
        parts: list[QWidget] = [self._chip] if self._chip is not None else []
        parts.extend(self._icon_actions)
        if self._action is not None:
            parts.append(self._action)
        return parts

    def _metrics(self) -> tuple[int, int, int, int, int]:
        t = control_tokens(self, "search_box")
        height = t.metric(f"height_{self._size}")
        inset = t.metric("inset") + t.metric("border_width")
        return height, inset, t.metric(f"padding_{self._size}"), t.metric("gap"), t.metric(f"icon_size_{self._size}")

    def _part_height(self, inner: int) -> int:
        cap = 32 if self._size == "lg" else 28 if self._size == "md" else 24
        return max(18, min(inner, cap))

    def _part_size(self, part: QWidget, inner: int) -> QSize:
        btn_h = self._part_height(inner)
        if isinstance(part, IconButton):
            return QSize(btn_h, btn_h)
        pad = (18 if part is self._action else 14) if self._size == "lg" else (14 if part is self._action else 10)
        hint = part.sizeHint()
        return QSize(max(hint.width(), btn_h + pad), btn_h)

    def _arrange(self) -> None:
        height, inset, padding, gap, icon = self._metrics()
        actual_h = self.height() if self.isVisible() else height
        inner = max(0, actual_h - 2 * inset)
        right_edge = self.width() - max(inset, (actual_h - self._part_height(inner)) // 2)
        x = right_edge
        placed: list[tuple[QWidget, QRect]] = []
        for part in reversed(self._trailing()):
            size = self._part_size(part, inner)
            x -= size.width()
            top = (actual_h - size.height()) // 2
            placed.append((part, QRect(QPoint(x, top), size)))
            x -= gap // 2
        clear_side = min(self._part_height(inner), icon + gap)
        x -= clear_side
        placed.append((self._clear, QRect(x, (actual_h - clear_side) // 2, clear_side, clear_side)))
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        for part, rect in placed:
            if rtl:
                rect.moveLeft(self.width() - rect.x() - rect.width())
            if isinstance(part, Button):
                if self._size == "lg":
                    pad = 18 if part is self._action else 14
                else:
                    pad = 14 if part is self._action else 10
                desired = {"radius": rect.height() // 2, "padding": pad}
                if part.style_overrides() != desired:
                    part.set_style_overrides(desired)
            elif isinstance(part, IconButton):
                desired_icon = {"radius": rect.height() // 2}
                if part.style_overrides() != desired_icon:
                    part.set_style_overrides(desired_icon)
                part.setIconSize(QSize(min(icon, rect.width() - 8), min(icon, rect.height() - 8)))
            part.setFixedSize(rect.size())
            part.move(rect.topLeft())
        start = padding + icon + gap
        end = self.width() - x + gap // 2
        if rtl:
            self.setTextMargins(end, 0, start, 0)
        else:
            self.setTextMargins(start, 0, end, 0)
        ring = [self, *self._trailing()]
        for before, after in zip(ring, ring[1:], strict=False):
            QWidget.setTabOrder(before, after)
        self.updateGeometry()
        self.update()

    def _sync_clear(self) -> None:
        self._clear.setVisible(bool(self.text()) and not self.isReadOnly() and self.isEnabled())

    def minimumSizeHint(self) -> QSize:
        height, inset, padding, gap, icon = self._metrics()
        parts = sum(self._part_size(p, height - 2 * inset).width() + gap // 2 for p in self._trailing())
        return QSize(padding + icon + gap + 6 * icon + icon + 2 * gap + parts + inset, height)

    def sizeHint(self) -> QSize:
        hint = self.minimumSizeHint()
        return QSize(max(hint.width(), hint.height() * 7), hint.height())

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        t = control_tokens(self, "search_box", theme)
        self.setFixedHeight(t.metric(f"height_{self._size}"))
        # QSS cannot style placeholder text; the palette role can.
        palette = self.palette()
        palette.setColor(QPalette.ColorRole.PlaceholderText, to_qcolor(t.color("placeholder")))
        self.setPalette(palette)
        self._arrange()
        # The buttons inside apply their own theme after this and reset their heights; place them again after that.
        QTimer.singleShot(0, self, self._arrange)

    # ---- events -------------------------------------------------------------------------------------------------
    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape and self.text() and not self.isReadOnly():
            self.clear()
            event.accept()
            return
        super().keyPressEvent(event)
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            event.accept()  # a search was requested; a dialog's default button must not fire as well

    def event(self, event: QEvent) -> bool:
        # Claim Escape before a dialog or window shortcut takes it, but only while there is something to clear.
        if (event.type() == QEvent.Type.ShortcutOverride and isinstance(event, QKeyEvent)
                and event.key() == Qt.Key.Key_Escape and self.text() and not self.isReadOnly()):
            event.accept()
            return True
        return super().event(event)

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        kind = event.type()
        if not hasattr(self, "_clear"):
            return
        if kind in (QEvent.Type.EnabledChange, QEvent.Type.ReadOnlyChange):
            self._sync_clear()
        elif kind == QEvent.Type.LayoutDirectionChange:
            self._arrange()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._arrange()

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        t = control_tokens(self, "search_box")
        size, padding = t.metric(f"icon_size_{self._size}"), t.metric(f"padding_{self._size}")
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        x = self.width() - padding - size if rtl else padding
        color = t.color("icon" if self.isEnabled() else "disabled_foreground")
        with QPainter(self) as painter:
            themed_icon("search", role=color).paint(painter, QRect(x, (self.height() - size) // 2, size, size))


def _check_debounce(value: int) -> int:
    if type(value) is not int:
        raise TypeError("debounce_ms must be a whole number of milliseconds")
    if value < 0:
        raise ValueError(f"debounce_ms must not be negative; got {value}")
    return value
