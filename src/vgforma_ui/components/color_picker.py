"""ColorPicker: hex colour entry with live swatch preview and QColorDialog."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QColorDialog, QHBoxLayout, QWidget

from vgforma_ui.components._base import set_props, themed
from vgforma_ui.components.button import Button
from vgforma_ui.components.text_input import TextInput
from vgforma_ui.theme.colors import is_hex_color, to_qcolor
from vgforma_ui.theme.tokens import ThemeSnapshot


class ColorPicker(QWidget):
    """Colour picker pairing a live swatch, hex field and system colour dialog.

        picker = ColorPicker("#2563EB")
        picker.color_changed.connect(apply_accent)
    """

    color_changed = Signal(str)

    def __init__(
        self,
        color: str | QColor = "#2563EB",
        parent: QWidget | None = None,
        *,
        alpha: bool = False,
    ) -> None:
        super().__init__(parent)
        set_props(self, vgf="color-picker")
        self._alpha = alpha
        self._hex = self._normalize(color)

        self._swatch = Button("", variant="outline", parent=self)
        self._swatch.setFixedSize(36, 36)
        self._swatch.setAccessibleName(self.tr("Choose colour"))
        self._swatch.clicked.connect(self.open_dialog)

        self._input = TextInput(self._hex, placeholder="#RRGGBB", parent=self)
        self._input.editingFinished.connect(self._commit_text)
        self.setFocusProxy(self._input)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        layout.addWidget(self._swatch)
        layout.addWidget(self._input, 1)

        self._sync_ui()
        self._apply_theme(themed(self))

    def hex(self) -> str:
        return self._hex

    def color(self) -> QColor:
        return to_qcolor(self._hex)

    def set_color(self, color: str | QColor) -> None:
        """Set colour programmatically without emitting :attr:`color_changed`."""
        self._hex = self._normalize(color)
        self._sync_ui()

    def open_dialog(self) -> str | None:
        options = QColorDialog.ColorDialogOption.ShowAlphaChannel if self._alpha else QColorDialog.ColorDialogOption(0)
        chosen = QColorDialog.getColor(self.color(), self, self.tr("Choose colour"), options)
        if chosen.isValid():
            fmt = QColor.NameFormat.HexArgb if self._alpha and chosen.alpha() < 255 else QColor.NameFormat.HexRgb
            next_hex = chosen.name(fmt).upper()
            if fmt == QColor.NameFormat.HexArgb:
                # Store as #RRGGBBAA per VGForma convention.
                next_hex = f"#{chosen.red():02X}{chosen.green():02X}{chosen.blue():02X}{chosen.alpha():02X}"
            changed = next_hex != self._hex
            self._hex = next_hex
            self._sync_ui()
            if changed:
                self.color_changed.emit(self._hex)
            return self._hex
        return None

    def _normalize(self, value: str | QColor) -> str:
        if isinstance(value, QColor):
            if not value.isValid():
                raise ValueError("invalid QColor")
            if self._alpha and value.alpha() < 255:
                return f"#{value.red():02X}{value.green():02X}{value.blue():02X}{value.alpha():02X}"
            return value.name(QColor.NameFormat.HexRgb).upper()
        text = str(value).strip()
        if not is_hex_color(text):
            raise ValueError(f"invalid hex colour {value!r}")
        return text.upper()

    def _sync_ui(self) -> None:
        self._input.setText(self._hex)
        self._input.set_error("")
        self._swatch.set_style_overrides({"background": self._hex[:7]})

    def _commit_text(self) -> None:
        raw = self._input.text().strip()
        if not is_hex_color(raw):
            self._input.set_error(self.tr("Enter a hex colour such as #2563EB."))
            return
        next_hex = raw.upper()
        changed = next_hex != self._hex
        self._hex = next_hex
        self._sync_ui()
        if changed:
            self.color_changed.emit(self._hex)

    def _apply_theme(self, _theme: ThemeSnapshot) -> None:
        self._sync_ui()
