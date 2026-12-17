"""A settings card that clips its contents during a reversible reveal."""
from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPointF, QRect, QRectF, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QHideEvent, QPainter, QPaintEvent, QPen, QResizeEvent
from PySide6.QtWidgets import QApplication, QFrame, QLayout, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from vgforma_ui.components._base import check_choice, set_props, themed
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.components.card import Card
from vgforma_ui.components.icons import Icon, themed_icon
from vgforma_ui.components.text import Separator, Text
from vgforma_ui.layouts.boxes import Column, Row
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


class SettingsRow(Row):
    """A title, optional description and leading icon with a native trailing widget.

    ``icon_style="tile"`` draws a named icon on a tinted square.
    """

    def __init__(self, title: str, control: QWidget, parent: QWidget | None = None, *,
                 description: str = "", icon: str | QWidget | None = None, icon_style: str = "plain") -> None:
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
        if leading is not None:
            self.add(leading)
        label = Text(title)
        label.setBuddy(control)
        self._description = Text(description, variant="caption")
        self._labels = Column(label, self._description, gap=1)
        self._description.setVisible(bool(description))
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
                 description: str = "", icon: str | QWidget | None = None) -> None:
        row = SettingsRow(title, control, description=description, icon=icon)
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
            text = row._labels.geometry().translated(row.pos())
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

    def __init__(self, title: str, content: QWidget, parent: QWidget | None = None, *, expanded: bool = False) -> None:
        if not title.strip():
            raise ValueError("SettingsExpander requires a title")
        super().__init__(parent)
        set_props(self, vgf="card", vgf_settings_expander="true")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.header = _Disclosure(title, self)
        set_props(self.header, vgf="disclosure")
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
