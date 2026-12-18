"""A settings card that clips its contents during a reversible reveal."""
from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPoint, QPointF, QRect, QRectF, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QHideEvent, QPainter, QPaintEvent, QPen, QResizeEvent
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QLayout,
    QLayoutItem,
    QPushButton,
    QSizePolicy,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from vgforma_ui.components._base import check_choice, set_props, themed, track_focus_visible
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.components.card import Card
from vgforma_ui.components.icons import Icon, themed_icon
from vgforma_ui.components.text import Separator, Text
from vgforma_ui.layouts.boxes import Column, Row
from vgforma_ui.layouts.flow import FlowLayout
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot


class _IconTile(QWidget):
    """A named icon on a rounded, lightly tinted square."""

    def __init__(self, name: str) -> None:
        self._icon = themed_icon(name, role="settings_section.tile_icon")
        super().__init__()
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._apply_theme(themed(self))

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        size = control_tokens(self, "settings_section", theme).metric("tile_size")
        self.setFixedSize(size, size)
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        t = control_tokens(self, "settings_section")
        fill = to_qcolor(t.color("tile_background"))
        fill.setAlphaF(fill.alphaF() * t.metric("tile_opacity") / 100)
        size = t.metric("tile_icon_size")
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(fill)
            painter.drawRoundedRect(QRectF(self.rect()), t.metric("tile_radius"), t.metric("tile_radius"))
            box = QRect(0, 0, size, size)
            box.moveCenter(self.rect().center())
            self._icon.paint(painter, box)


class _ResponsiveRowLayout(FlowLayout):
    """Two groups on one line when there is room for the title and control."""

    def __init__(self, parent: QWidget, labels: QWidget, title: Text, group: QWidget, control: QWidget) -> None:
        super().__init__(parent, gap=3)
        self._labels = labels
        self._title = title
        self.addWidget(group)
        self.addWidget(control)

    def _arrange(self, rect: QRect, *, apply: bool) -> int:
        items = self._visible_items()
        if len(items) != 2:
            return super()._arrange(rect, apply=apply)

        leading, control = items
        gap = self.spacing()
        width = max(0, rect.width())
        label_width = self._labels.minimumSizeHint().width()
        title_extra = max(0, self._title.sizeHint().width() - label_width)
        control_width = max(control.minimumSize().width(), min(width, control.sizeHint().width()))
        control_height = self._item_height(control, control_width)
        side_width = width - gap - control_width
        full_height = self._item_height(leading, width)
        stacked = side_width < leading.minimumSize().width() + title_extra
        if not stacked:
            side_height = self._item_height(leading, side_width)
            stacked = side_height > full_height + gap + control_height

        leading_width = width if stacked else side_width
        leading_height = full_height if stacked else side_height
        height = leading_height + gap + control_height if stacked else max(leading_height, control_height)
        if apply:
            direction = self.parentWidget().layoutDirection()
            if stacked:
                first_y, control_y = rect.y(), rect.y() + leading_height + gap
                indent = max(0, leading.minimumSize().width() - label_width)
                control_x = rect.x() + (indent if control_width + indent <= width else 0)
            else:
                first_y = rect.y() + (height - leading_height) // 2
                control_y = rect.y() + (height - control_height) // 2
                control_x = rect.x() + width - control_width
            first_box = QRect(rect.x(), first_y, leading_width, leading_height)
            control_box = QRect(control_x, control_y, control_width, control_height)
            leading.setGeometry(QStyle.visualRect(direction, rect, first_box))
            control.setGeometry(QStyle.visualRect(direction, rect, control_box))
        return height

    @staticmethod
    def _item_height(item: QLayoutItem, width: int) -> int:
        height = item.heightForWidth(width) if item.hasHeightForWidth() else -1
        if height < 0:
            height = item.sizeHint().height()
        return max(item.minimumSize().height(), min(item.maximumSize().height(), height))


class SettingsRow(Row):
    """A title, optional description and leading icon with a native trailing widget.

    ``icon_style="tile"`` draws a named icon on a tinted square. With ``responsive=True``, the control
    wraps below its label when the available width is too narrow to place them side by side.
    """

    def __init__(self, title: str, control: QWidget, parent: QWidget | None = None, *,
                 description: str = "", icon: str | QWidget | None = None, icon_style: str = "plain",
                 responsive: bool = False) -> None:
        if not title.strip():
            raise ValueError("SettingsRow requires a title")
        check_choice("icon_style", icon_style, ("plain", "tile"))
        if icon_style == "tile" and not isinstance(icon, str):
            raise ValueError("icon_style='tile' needs a named icon")
        self._inset = False
        leading: QWidget | None = None
        if isinstance(icon, str):
            leading = _IconTile(icon) if icon_style == "tile" else Icon(icon)
        elif icon is not None:
            leading = icon
        super().__init__(parent=parent, gap=3, align="center")
        label = Text(title)
        label.setBuddy(control)
        self._description = Text(description, variant="caption")
        self._labels = Column(label, self._description, gap=1)
        self._description.setVisible(bool(description))
        if responsive:
            group = Row(gap=3, align="center")
            if leading is not None:
                group.add(leading)
            group.add(self._labels, 1)
            host = QWidget()
            _ResponsiveRowLayout(host, self._labels, label, group, control)
            self.add(host, 1)
        else:
            if leading is not None:
                self.add(leading)
            self.add(self._labels, 1)
            self.add(control)
        self.control = control

    def description(self) -> str:
        return self._description.text()

    def set_description(self, text: str) -> None:
        if text != self._description.text():
            self._description.setText(text)
            self._description.setVisible(bool(text))

    def _set_inset(self) -> None:
        """Take the row padding of a SettingsSection."""
        self._inset = True
        self._apply_theme(current_theme())

    def _apply_theme(self, t: ThemeSnapshot) -> None:
        super()._apply_theme(t)
        if getattr(self, "_inset", False):
            tokens = control_tokens(self, "settings_section", t)
            x, y = tokens.metric("row_padding"), tokens.metric("row_padding_vertical")
            self.layout().setContentsMargins(x, y, x, y)


class SettingsCard(Card):
    """One settings row on a card surface. Use SettingsRow directly for grouped controls."""

    def __init__(self, title: str, control: QWidget, parent: QWidget | None = None, *,
                 description: str = "", icon: str | QWidget | None = None, responsive: bool = False) -> None:
        row = SettingsRow(title, control, description=description, icon=icon, responsive=responsive)
        super().__init__(row, parent=parent)
        self.control = control


class _SectionBody(QFrame):
    """Paints the section's surface and the hairlines between its visible rows."""

    def __init__(self, card: bool) -> None:
        super().__init__()
        self.card = card
        self.rows: list[SettingsRow] = []
        QVBoxLayout(self)
        self._apply_theme(themed(self))

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        border = control_tokens(self, "settings_section", theme).metric("border_width") if self.card else 0
        self.layout().setContentsMargins(border, border, border, border)
        self.layout().setSpacing(0)
        self.update()

    def hairlines(self) -> list[QRect]:
        t = control_tokens(self, "settings_section")
        width = t.metric("separator_width")
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        visible = [row for row in self.rows if not row.isHidden()]
        lines = []
        for row in visible[1:]:
            text = QRect(row._labels.mapTo(self, QPoint()), row._labels.size())
            end = t.metric("row_padding")
            left, right = (end, text.right() + 1) if rtl else (text.left(), self.width() - end)
            lines.append(QRect(left, row.y(), max(0, right - left), width))
        return lines

    def paintEvent(self, event: QPaintEvent) -> None:
        t = control_tokens(self, "settings_section")
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            if self.card:
                border = t.metric("border_width")
                half = border / 2
                painter.setPen(QPen(to_qcolor(t.color("border")), border) if border else Qt.PenStyle.NoPen)
                painter.setBrush(to_qcolor(t.color("background")))
                painter.drawRoundedRect(QRectF(self.rect()).adjusted(half, half, -half, -half),
                                        t.metric("radius"), t.metric("radius"))
            for line in self.hairlines():
                painter.fillRect(line, to_qcolor(t.color("separator")))


@styleable
class SettingsSection(QWidget):
    """A titled group of settings rows on one card, with hairlines between the rows.

    Use ``card=False`` inside another surface, such as a ``SettingsExpander``.
    """

    def __init__(self, *rows: SettingsRow, title: str = "", card: bool = True, parent: QWidget | None = None) -> None:
        for row in rows:
            self._check(row)
        super().__init__(parent)
        self._heading = Text(title, variant="heading")
        self._heading.setVisible(bool(title))
        self._body = _SectionBody(card)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._heading)
        layout.addWidget(self._body)
        self._apply_theme(themed(self))
        for row in rows:
            self.add(row)

    @staticmethod
    def _check(row: object) -> None:
        if not isinstance(row, SettingsRow):
            raise TypeError(f"SettingsSection holds SettingsRow widgets; got {type(row).__name__}")

    def add(self, row: SettingsRow) -> None:
        self._check(row)
        self._body.rows.append(row)
        self._body.layout().addWidget(row)
        row._set_inset()

    def title(self) -> str:
        return self._heading.text()

    def set_title(self, text: str) -> None:
        if text != self._heading.text():
            self._heading.setText(text)
            self._heading.setVisible(bool(text))

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        self.layout().setSpacing(control_tokens(self, "settings_section", theme).metric("heading_gap"))


class _Disclosure(QPushButton):
    progress = 0.0

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        t = control_tokens(self, "settings_expander")
        width = t.metric("indicator_width")
        if not width:
            return
        offset = t.metric("indicator_offset")
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.translate(offset if rtl else self.width() - offset, self.height() / 2)
        painter.rotate(180 * self.progress)
        pen = QPen(to_qcolor(t.color("indicator" if self.isEnabled() else "disabled_indicator")), width)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        r = t.metric("indicator_extent")
        painter.drawPolyline([QPointF(-r, -r / 2), QPointF(0, r / 2), QPointF(r, -r / 2)])
        painter.end()


@styleable
class SettingsExpander(QFrame):
    """Expandable settings group. The caller supplies a content widget owned by this card."""

    expanded_changed = Signal(bool)

    def __init__(
        self, title: str, content: QWidget, parent: QWidget | None = None, *,
        expanded: bool = False, card: bool = True,
    ) -> None:
        if not title.strip():
            raise ValueError("SettingsExpander requires a title")
        super().__init__(parent)
        self._card = card
        if card:
            set_props(self, vgf="card", vgf_settings_expander="true")
        else:
            set_props(self, vgf="settings-expander-plain")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.header = _Disclosure(title, self)
        set_props(self.header, vgf="disclosure")
        track_focus_visible(self.header, repolish_on_change=True)
        self.header.setCheckable(True)
        self.header.setAutoDefault(False)
        self.header.setChecked(expanded)
        self.header.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFocusProxy(self.header)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self.header)
        self._clip = QWidget(self)
        inner = QVBoxLayout(self._clip)
        inner.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        inner.setContentsMargins(0, 0, 0, 0)
        inner.setSpacing(0)
        self._separator = Separator()
        set_props(self._separator, vgf_expander_separator="true")
        inner.addWidget(self._separator)
        inner.addWidget(content)
        outer.addWidget(self._clip)
        # Paint the outline after the header and body so neither can cover its rounded edge.
        self._outline = QFrame(self)
        set_props(self._outline, vgf="settings-expander-outline")
        self._outline.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._outline.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self._outline.setGeometry(self.rect())
        self._outline.raise_()
        if not card:
            self._separator.hide()
            self._outline.hide()
        self._animation = QVariantAnimation(self)
        self._animation.valueChanged.connect(self._reveal)
        self._animation.finished.connect(self._settle)
        self.header.toggled.connect(self._toggle)
        self._apply_theme(themed(self))
        self._settle()

    def is_expanded(self) -> bool:
        return self.header.isChecked()

    def set_expanded(self, expanded: bool) -> None:
        self.header.setChecked(expanded)

    def _apply_theme(self, t: ThemeSnapshot) -> None:
        self._animation.setEasingCurve(QEasingCurve.Type[t.easing])
        style = control_tokens(self, "settings_expander", t)
        self.header.setMinimumHeight(style.metric("header_height"))
        self._separator.setFixedHeight(style.metric("separator_width"))
        if not style.metric("motion"):
            self._settle()

    def _toggle(self, expanded: bool) -> None:
        self._animation.stop()
        focus = QApplication.focusWidget()
        if not expanded and focus and self._clip.isAncestorOf(focus):
            self.header.setFocus()
        duration = control_tokens(self, "settings_expander").metric("motion")
        if self.isVisible() and duration:
            self._clip.show()
            self._reveal(self.header.progress)
            self._animation.setDuration(duration)
            self._animation.setStartValue(self.header.progress)
            self._animation.setEndValue(float(expanded))
            self._animation.start()
        else:
            self._settle()
        self.expanded_changed.emit(expanded)

    def _reveal(self, progress: float) -> None:
        self.header.progress = progress
        self.header.update()
        self._clip.setFixedHeight(round(progress * self._clip.sizeHint().height()))

    def _settle(self) -> None:
        self._animation.stop()
        expanded = self.is_expanded()
        self.header.progress = float(expanded)
        self.header.update()
        self._clip.setVisible(expanded)
        self._clip.setMinimumHeight(0)
        self._clip.setMaximumHeight(self.maximumHeight())
        self.updateGeometry()

    def resizeEvent(self, event: QResizeEvent) -> None:
        self._outline.setGeometry(self.rect())
        super().resizeEvent(event)

    def hideEvent(self, event: QHideEvent) -> None:
        self._settle()
        super().hideEvent(event)
