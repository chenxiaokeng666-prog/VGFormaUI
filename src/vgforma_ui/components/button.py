"""Button: a QPushButton with variants, sizes and a busy state."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from PySide6.QtCore import QRect, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QIcon, QKeyEvent, QMouseEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QPushButton, QStyle, QStyleOptionButton, QStylePainter, QWidget

from vgforma_ui.components import _button_style, _style
from vgforma_ui.components._base import check_choice, repolish, set_props, themed, track_focus_visible
from vgforma_ui.components._state import SelectedStateMixin
from vgforma_ui.components.icons import _make_icon, themed_icon
from vgforma_ui.styles.qss import TONES, button_ink, button_variants
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import SIZES, ThemeSnapshot


@dataclass(frozen=True)
class ButtonAppearance:
    """Optional local overrides in logical pixels. Other values follow theme changes."""

    radius: int | None = None
    padding: int | None = None
    font_weight: int | None = None

    def stylesheet(self, theme: ThemeSnapshot) -> str:
        props = []
        for name, value, low, high, unit in (
            ("border-radius", self.radius, 0, 999, "px"),
            ("font-weight", self.font_weight, 100, 900, ""),
            ("padding", self.padding, 0, 256, "px"),
        ):
            if value is None:
                continue
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f"invalid {name}")
            if name == "padding":
                props.extend([f"padding-left:{value}px", f"padding-right:{value}px"])
            else:
                props.append(f"{name}:{value}{unit}")
        selector = 'QPushButton[vgf="button"]'
        sheet = selector + " {" + ";".join(props) + "}" if props else ""
        if self.padding is not None:
            shift = theme.border("emphasis") - theme.border("standard")
            pad = max(0, self.padding - shift)
            sheet += f"{selector}:focus {{ padding-left:{pad}px; padding-right:{pad}px; }}"
        return sheet


_ACTIVATE_KEYS = {Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Select}


class Button(_style.StyledComponent, SelectedStateMixin, QPushButton):
    """A push button.

    Args:
        text: Label. Icon-only buttons should use ``IconButton`` or set an accessible name.
        variant: primary, secondary, outline, ghost, danger, soft or a theme-defined variant.
        tone: Optional semantic colour for primary and soft buttons.
        shape: rounded, square or pill.
        appearance: Local radius, horizontal padding and weight overrides.
        size: ``sm``, ``md`` or ``lg`` (minimum heights from the ``control_height`` tokens).
        icon: Optional icon shown before the label: a QIcon, or a named icon that takes the label's colour.
        style: Overrides for this button only, such as ``{"background": "#7C3AED", "radius": 20}``. A ``background``
            brings matching text, hover and pressed colours unless those are given too.
        look: The name of a style registered with ``ThemeManager.register_look``. ``style`` wins over it.

    ``clicked`` is the normal QPushButton signal. While :meth:`set_loading` is on, the button keeps its size and
    label space, shows a spinner, reports itself busy to assistive technology and ignores mouse and keyboard
    activation, so a slow action cannot be started twice.
    """

    loading_changed = Signal(bool)

    def __init__(
        self,
        text: str = "",
        parent: QWidget | None = None,
        *,
        variant: str = "primary",
        size: str = "md",
        icon: str | QIcon | None = None,
        tone: str | None = None,
        shape: str = "rounded",
        appearance: ButtonAppearance | None = None,
        style: Mapping[str, object] | None = None,
        look: str | None = None,
    ) -> None:
        self._overrides = _style.WidgetStyle(_button_style.SCHEMA, style, look)
        self._style_id = ""
        self._icon_name = icon if isinstance(icon, str) else None
        if self._icon_name is not None:
            themed_icon(self._icon_name)  # raises for an unknown name, before anything is created
        super().__init__(text, parent)
        self._variant = check_choice("variant", variant, button_variants(current_theme()))
        self._tone = check_choice("tone", tone, TONES) if tone is not None else ""
        if self._tone and variant not in ("primary", "soft"):
            raise ValueError("tone requires primary or soft")
        check_choice("shape", shape, ("rounded", "square", "pill"))
        self._size = check_choice("size", size, SIZES)
        self._loading = False
        self._angle = 0
        self._saved_description = ""
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        # "vgf_size", not "size": QWidget already has a built-in `size` property, which a string can't replace.
        set_props(self, vgf="button", variant=self._variant, vgf_size=self._size, vgf_tone=self._tone,
                  vgf_shape=shape)
        self._appearance = appearance
        # Validate before subscribing so failed construction leaves no live theme listener.
        self._owned_sheet = appearance.stylesheet(current_theme()) if appearance else ""
        if self._owned_sheet:
            self.setStyleSheet(self._owned_sheet)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        track_focus_visible(self, repolish_on_change=True)
        if isinstance(icon, QIcon):
            self.setIcon(icon)
        self._apply_theme(themed(self))
        self._style_ready = True

    # ---- per-widget style ---------------------------------------------------------------------------------------
    def _sync_sheet(self, t: ThemeSnapshot, variant: str) -> None:
        sheet = self._appearance.stylesheet(t) if self._appearance else ""
        if self._overrides:
            if not self._style_id:
                self._style_id = _style.unique_id()
                self.setProperty("vgf_style_id", self._style_id)
            sheet += _button_style.sheet(self._overrides, t, self._style_id, variant, self._size)
        # Only replace a style sheet this button wrote itself.
        if sheet != self._owned_sheet and self.styleSheet() == self._owned_sheet:
            self._owned_sheet = sheet
            self.setStyleSheet(sheet)

    # ---- variant / size -----------------------------------------------------------------------------------------
    def variant(self) -> str:
        return self._variant

    def set_variant(self, variant: str) -> None:
        if self._tone and variant not in ("primary", "soft"):
            raise ValueError("tone requires primary or soft")
        self._variant = check_choice("variant", variant, button_variants(current_theme()))
        if set_props(self, variant=variant):
            self._apply_theme(current_theme())
            repolish(self)

    def button_size(self) -> str:
        return self._size

    def set_size(self, size: str) -> None:
        self._size = check_choice("size", size, SIZES)
        if set_props(self, vgf_size=size):
            self._apply_theme(current_theme())
            repolish(self)

    # ---- loading ------------------------------------------------------------------------------------------------
    def is_loading(self) -> bool:
        return self._loading

    def set_loading(self, loading: bool) -> None:
        loading = bool(loading)
        if loading == self._loading:
            return
        self._loading = loading
        if loading:
            self._saved_description = self.accessibleDescription()
            self.setAccessibleDescription(self.tr("Busy"))
            self.setCursor(Qt.CursorShape.BusyCursor)
            if current_theme().motion("normal") > 0:
                self._timer.start()
        else:
            self._timer.stop()
            self.setAccessibleDescription(self._saved_description)
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.update()
        self.loading_changed.emit(loading)

    def _tick(self) -> None:
        self._angle = (self._angle + 8) % 360
        self.update()

    # Block user activation while busy. Programmatic click() still works, by design.
    def mousePressEvent(self, e: QMouseEvent) -> None:
        if self._loading:
            e.accept()
            return
        super().mousePressEvent(e)

    def mouseReleaseEvent(self, e: QMouseEvent) -> None:
        if self._loading:
            e.accept()
            return
        super().mouseReleaseEvent(e)

    def keyPressEvent(self, e: QKeyEvent) -> None:
        if self._loading and e.key() in _ACTIVATE_KEYS:
            e.accept()
            return
        super().keyPressEvent(e)

    def keyReleaseEvent(self, e: QKeyEvent) -> None:
        if self._loading and e.key() in _ACTIVATE_KEYS:
            e.accept()
            return
        super().keyReleaseEvent(e)

    # ---- theme / paint ------------------------------------------------------------------------------------------
    def _apply_theme(self, t: ThemeSnapshot) -> None:
        active = self._variant if self._variant in button_variants(t) else "secondary"
        self._overrides.refresh(self)
        _style.apply_effects(self, self._overrides.values(t), t)
        self._sync_sheet(t, active)
        if set_props(self, variant=active):
            repolish(self)
        if self._icon_name is not None:
            self.setIcon(self._themed_icon(t, active))
        self.setMinimumHeight(t.control(f"button.{active}").metric(f"height_{self._size}"))
        if self._loading:
            if t.motion():
                self._timer.start()
            else:
                self._timer.stop()
            self.update()

    def _themed_icon(self, t: ThemeSnapshot, variant: str) -> QIcon:
        role = f"button:{variant}:{self._tone}:normal"
        if self._overrides:
            looks = _button_style.colors(self._overrides, t, variant)
            ink = looks.get("", {}).get("foreground")
            off = looks.get("disabled", {}).get("foreground")
            if ink or off:
                return _make_icon(self._icon_name, ink or role, rtl=False,
                                  disabled_role=off or f"button:{variant}:{self._tone}:disabled")
        return themed_icon(self._icon_name, role=role)

    def _spinner_color(self, t: ThemeSnapshot) -> str:
        variant = str(self.property("variant"))
        if self._overrides:
            looks = _button_style.colors(self._overrides, t, variant)
            state = "" if self.isEnabled() else "disabled"
            ink = looks.get(state, {}).get("foreground")
            if ink:
                return ink
        return button_ink(t, variant, self._tone)

    def _active_variant(self) -> str:
        t = current_theme()
        return self._variant if self._variant in button_variants(t) else "secondary"

    def _icon_gap(self) -> int:
        return current_theme().control(f"button.{self._active_variant()}").metric("icon_gap")

    def sizeHint(self) -> QSize:
        hint = super().sizeHint()
        if not self.icon().isNull() and self.text():
            hint.setWidth(hint.width() + max(0, self._icon_gap() - 4))
        return hint

    def minimumSizeHint(self) -> QSize:
        hint = super().minimumSizeHint()
        if not self.icon().isNull() and self.text():
            hint.setWidth(hint.width() + max(0, self._icon_gap() - 4))
        return hint

    def paintEvent(self, e: QPaintEvent) -> None:
        if not self._loading:
            if self.icon().isNull() or not self.text():
                super().paintEvent(e)
                return
            opt = QStyleOptionButton()
            self.initStyleOption(opt)
            icon, label, icon_size = QIcon(opt.icon), opt.text, opt.iconSize
            opt.icon = QIcon()
            opt.text = ""
            painter = QStylePainter(self)
            painter.drawControl(QStyle.ControlElement.CE_PushButton, opt)
            contents = self.style().subElementRect(QStyle.SubElement.SE_PushButtonContents, opt, self)
            gap = self._icon_gap()
            metrics = painter.fontMetrics()
            text_w = metrics.horizontalAdvance(label)
            total_w = min(contents.width(), icon_size.width() + gap + text_w)
            start_x = contents.x() + max(0, (contents.width() - total_w) // 2)
            rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
            if rtl:
                icon_x = start_x + total_w - icon_size.width()
                text_x = start_x
                text_w_avail = max(0, icon_x - gap - text_x)
            else:
                icon_x = start_x
                text_x = start_x + icon_size.width() + gap
                text_w_avail = max(0, start_x + total_w - text_x)
            icon_rect = QRect(icon_x, contents.y() + (contents.height() - icon_size.height()) // 2,
                              icon_size.width(), icon_size.height())
            mode = QIcon.Mode.Normal if self.isEnabled() else QIcon.Mode.Disabled
            state = QIcon.State.On if self.isChecked() else QIcon.State.Off
            icon.paint(painter, icon_rect, Qt.AlignmentFlag.AlignCenter, mode, state)
            text_rect = QRect(text_x, contents.y(), text_w_avail, contents.height())
            painter.setPen(opt.palette.buttonText().color())
            painter.drawText(text_rect, Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextShowMnemonic, label)
            return
        # Draw the button frame without its label, then a spinner in the middle: same size, no jump.
        opt = QStyleOptionButton()
        self.initStyleOption(opt)
        opt.text = ""
        opt.icon = QIcon()
        painter = QStylePainter(self)
        painter.drawControl(QStyle.ControlElement.CE_PushButton, opt)
        t = current_theme()
        d = max(10.0, min(self.height(), self.width()) * 0.45)
        rect = QRectF((self.width() - d) / 2, (self.height() - d) / 2, d, d)
        color = to_qcolor(self._spinner_color(t))
        pen = QPen(color, 2)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(pen)
        painter.drawArc(rect, -self._angle * 16, 270 * 16)
