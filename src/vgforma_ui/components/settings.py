"""A settings card that clips its contents during a reversible reveal."""
from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPointF, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QHideEvent, QPainter, QPaintEvent, QPen, QResizeEvent
from PySide6.QtWidgets import QApplication, QFrame, QLayout, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from vgforma_ui.components._base import set_props, themed
from vgforma_ui.components.card import Card
from vgforma_ui.components.icons import Icon
from vgforma_ui.components.text import Separator, Text
from vgforma_ui.layouts.boxes import Column, Row
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot


class SettingsRow(Row):
    """A title, optional description and leading icon with a native trailing widget."""

    def __init__(self, title: str, control: QWidget, parent: QWidget | None = None, *,
                 description: str = "", icon: str | QWidget | None = None) -> None:
        if not title.strip():
            raise ValueError("SettingsRow requires a title")
        super().__init__(parent=parent, gap=3, align="center")
        if icon is not None:
            self.add(Icon(icon) if isinstance(icon, str) else icon)
        label = Text(title)
        label.setBuddy(control)
        labels = Column(label, gap=1)
        if description:
            labels.add(Text(description, variant="muted"))
        self.add(labels, 1)
        self.add(control)
        self.control = control


class SettingsCard(Card):
    """One settings row on a card surface. Use SettingsRow directly for grouped controls."""

    def __init__(self, title: str, control: QWidget, parent: QWidget | None = None, *,
                 description: str = "", icon: str | QWidget | None = None) -> None:
        row = SettingsRow(title, control, description=description, icon=icon)
        super().__init__(row, parent=parent)
        self.control = control


class _Disclosure(QPushButton):
    progress = 0.0

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        t = current_theme().control("settings_expander")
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
        style = t.control("settings_expander")
        self.header.setMinimumHeight(style.metric("header_height"))
        self._separator.setFixedHeight(style.metric("separator_width"))
        if not style.metric("motion"):
            self._settle()

    def _toggle(self, expanded: bool) -> None:
        self._animation.stop()
        focus = QApplication.focusWidget()
        if not expanded and focus and self._clip.isAncestorOf(focus):
            self.header.setFocus()
        duration = current_theme().control("settings_expander").metric("motion")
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
