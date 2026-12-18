"""PropertyGrid: typed key-value editor for object and inspector properties."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFormLayout, QWidget

from vgforma_ui.components._base import check_choice, set_props
from vgforma_ui.components.combo_box import ComboBox
from vgforma_ui.components.number_box import NumberBox
from vgforma_ui.components.switch import Switch
from vgforma_ui.components.text import Text
from vgforma_ui.components.text_input import TextInput


@dataclass(frozen=True)
class PropertyItem:
    """One editable or read-only row in :class:`PropertyGrid`."""

    key: str
    label: str
    value: Any
    kind: str = "text"  # "text", "bool", "int", "float", "choice"
    choices: Sequence[str] = ()
    read_only: bool = False

    def __post_init__(self) -> None:
        check_choice("kind", self.kind, ("text", "bool", "int", "float", "choice"))


class PropertyGrid(QWidget):
    """Typed property inspector rendering labelled editors per property kind.

        grid = PropertyGrid([PropertyItem("name", "Name", "Ring"), PropertyItem("active", "Active", True, kind="bool")])
        grid.value_changed.connect(update_model)
    """

    value_changed = Signal(str, object)

    def __init__(self, properties: Sequence[PropertyItem] = (), parent: QWidget | None = None) -> None:
        super().__init__(parent)
        set_props(self, vgf="property-grid")
        self._editors: dict[str, tuple[PropertyItem, QWidget]] = {}
        self._form = QFormLayout(self)
        self._form.setContentsMargins(0, 0, 0, 0)
        self._form.setSpacing(8)
        if properties:
            self.set_properties(properties)

    def set_properties(self, properties: Sequence[PropertyItem]) -> None:
        while self._form.rowCount():
            self._form.removeRow(0)
        self._editors.clear()
        for prop in properties:
            editor = self._make_editor(prop)
            self._editors[prop.key] = (prop, editor)
            self._form.addRow(Text(prop.label, variant="body", parent=self), editor)

    def value(self, key: str) -> Any:
        prop, editor = self._editors[key]
        if prop.kind == "bool":
            return editor.isChecked()  # type: ignore[attr-defined]
        if prop.kind in ("int", "float"):
            val = editor.value()  # type: ignore[attr-defined]
            return int(round(val)) if prop.kind == "int" else float(val)
        if prop.kind == "choice":
            return editor.currentText()  # type: ignore[attr-defined]
        return editor.text()  # type: ignore[attr-defined]

    def set_value(self, key: str, value: Any) -> None:
        """Set property value programmatically without emitting :attr:`value_changed`."""
        prop, editor = self._editors[key]
        editor.blockSignals(True)
        try:
            if prop.kind == "bool":
                editor.setChecked(bool(value))  # type: ignore[attr-defined]
            elif prop.kind in ("int", "float"):
                editor.set_value(float(value))  # type: ignore[attr-defined]
            elif prop.kind == "choice":
                editor.setCurrentText(str(value))  # type: ignore[attr-defined]
            else:
                editor.setText(str(value))  # type: ignore[attr-defined]
        finally:
            editor.blockSignals(False)

    def _make_editor(self, prop: PropertyItem) -> QWidget:
        if prop.kind == "bool":
            sw = Switch(prop.label, checked=bool(prop.value), state_text=True, parent=self)
            sw.set_read_only(prop.read_only)
            sw.toggled.connect(lambda v, k=prop.key: self.value_changed.emit(k, bool(v)))
            return sw
        if prop.kind in ("int", "float"):
            nb = NumberBox(
                self,
                value=float(prop.value),
                minimum=-1_000_000,
                maximum=1_000_000,
                decimals=0 if prop.kind == "int" else 2,
            )
            nb.set_read_only(prop.read_only)
            nb.value_changed.connect(
                lambda v, k=prop.key, is_int=(prop.kind == "int"): self.value_changed.emit(
                    k, int(round(v)) if is_int else float(v),
                ),
            )
            return nb
        if prop.kind == "choice":
            cb = ComboBox(prop.label, list(prop.choices), self)
            cb.setCurrentText(str(prop.value))
            cb.set_read_only(prop.read_only)
            cb.currentTextChanged.connect(lambda t, k=prop.key: self.value_changed.emit(k, t))
            return cb
        ti = TextInput(str(prop.value), parent=self)
        ti.set_read_only(prop.read_only)
        ti.editingFinished.connect(lambda k=prop.key, w=ti: self.value_changed.emit(k, w.text()))
        return ti
