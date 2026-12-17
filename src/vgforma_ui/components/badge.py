"""A short label that marks a state or a count."""
from __future__ import annotations

from PySide6.QtCore import QRect, QRectF, QSize, Qt
from PySide6.QtGui import QFont, QFontMetrics, QPainter, QPaintEvent
from PySide6.QtWidgets import QLabel, QSizePolicy, QWidget

from vgforma_ui.components._base import check_choice, set_props, themed
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.controls import ink_on
from vgforma_ui.theme.tokens import ThemeSnapshot

_TONES = ("neutral", "accent", "info", "success", "warning", "danger")
_VARIANTS = ("soft", "solid", "dot")


@styleable
class Badge(QLabel):
    """A state label or count, as a tinted pill, a solid pill or a dot with text.

    The text carries the meaning; ``tone`` only reinforces it. Give a bare count a fuller accessible name, such as
    "12 new results".
    """

    def __init__(
        self, text: str, parent: QWidget | None = None, *, tone: str = "neutral", variant: str = "soft",
    ) -> None:
        if not text.strip():
            raise ValueError("text must not be empty: a badge never shows state by colour alone")
        check_choice("tone", tone, _TONES)
        check_choice("variant", variant, _VARIANTS)
        super().__init__(parent)
        self._tone = tone
        self._variant = variant
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setText(text)
        set_props(self, vgf="badge")
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._describe()
        self._apply_theme(themed(self))

    def tone(self) -> str:
        return self._tone

    def set_tone(self, value: str) -> None:
        if check_choice("tone", value, _TONES) != self._tone:
            self._tone = value
            self._describe()
            self.update()

    def variant(self) -> str:
        return self._variant

    def set_variant(self, value: str) -> None:
        if check_choice("variant", value, _VARIANTS) != self._variant:
            self._variant = value
            self.updateGeometry()
            self.update()

    def set_count(self, count: int, *, maximum: int = 99) -> None:
        """Show ``count``, or ``"<maximum>+"`` when it is larger."""
        if type(count) is not int or type(maximum) is not int:
            raise TypeError("count and maximum must be integers")
        if count < 0:
            raise ValueError(f"count must not be negative; got {count}")
        if maximum < 1:
            raise ValueError(f"maximum must be at least 1; got {maximum}")
        self.setText(f"{maximum}+" if count > maximum else str(count))

    def _describe(self) -> None:
        spoken = {
            "neutral": "", "accent": "", "info": self.tr("Information"), "success": self.tr("Success"),
            "warning": self.tr("Warning"), "danger": self.tr("Error"),
        }
        self.setAccessibleDescription(spoken[self._tone])

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        self.updateGeometry()
        self.update()

    def _font(self) -> QFont:
        t = control_tokens(self, "badge")
        font = QFont(self.font())
        font.setPixelSize(t.metric("font_size"))
        font.setWeight(QFont.Weight(t.metric("font_weight")))
        return font

    def sizeHint(self) -> QSize:
        t = control_tokens(self, "badge")
        metrics = QFontMetrics(self._font())
        text = metrics.horizontalAdvance(self.text())
        height = max(t.metric("height"), metrics.height())
        if self._variant == "dot":
            return QSize(t.metric("dot_size") + t.metric("gap") + text, height)
        return QSize(max(height, text + 2 * t.metric("padding")), height)

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    def paintEvent(self, event: QPaintEvent) -> None:
        t = control_tokens(self, "badge")
        enabled = self.isEnabled()
        tone = t.color(self._tone)
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setFont(self._font())
            painter.setPen(Qt.PenStyle.NoPen)
            text_rect = self.rect()
            ink = to_qcolor(t.color("foreground" if enabled else "disabled_foreground"))
            if self._variant == "dot":
                size, gap = t.metric("dot_size"), t.metric("gap")
                rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
                x = self.width() - size if rtl else 0
                painter.setBrush(to_qcolor(tone if enabled else t.color("disabled_foreground")))
                painter.drawEllipse(QRectF(x, (self.height() - size) / 2, size, size))
                text_rect = QRect(0 if rtl else size + gap, 0, self.width() - size - gap, self.height())
            else:
                if not enabled:
                    fill = to_qcolor(t.color("disabled_background"))
                elif self._variant == "solid":
                    fill = to_qcolor(tone)
                    ink = to_qcolor(ink_on(tone))
                else:
                    fill = to_qcolor(tone)
                    fill.setAlphaF(fill.alphaF() * t.metric("soft_opacity") / 100)
                radius = min(t.metric("radius"), self.height() / 2)
                painter.setBrush(fill)
                painter.drawRoundedRect(QRectF(self.rect()), radius, radius)
            painter.setPen(ink)
            painter.drawText(text_rect, Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextDontClip, self.text())
