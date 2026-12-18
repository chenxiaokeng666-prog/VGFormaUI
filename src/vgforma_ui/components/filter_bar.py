"""FilterBar: wrapping row of removable active filter chips and a Clear all action."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QWidget

from vgforma_ui.components.button import Button
from vgforma_ui.components.link_button import LinkButton
from vgforma_ui.layouts.flow import FlowLayout


class FilterBar(QWidget):
    """Displays active filters as removable chips with a Clear all link.

        bar = FilterBar()
        bar.add_filter("type", "3D Models", category="Type")
        bar.filter_removed.connect(drop_filter)
        bar.cleared.connect(reset_all)
    """

    filter_removed = Signal(str)
    cleared = Signal()

    def __init__(self, parent: QWidget | None = None, *, clear_text: str = "") -> None:
        super().__init__(parent)
        self._chips: dict[str, tuple[str, Button]] = {}
        chips_host = QWidget(self)
        self._layout = FlowLayout(chips_host, gap=6)
        self._clear = LinkButton(clear_text or self.tr("Clear all"), parent=self)
        self._clear.clicked.connect(self.clear)
        self._clear.hide()
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(8)
        outer.addWidget(chips_host, 1)
        outer.addWidget(self._clear, 0, Qt.AlignmentFlag.AlignTop)
        self.hide()

    def filters(self) -> dict[str, str]:
        return {key: text for key, (text, _) in self._chips.items()}

    def add_filter(self, key: str, label: str, *, category: str = "") -> None:
        if not key.strip() or not label.strip():
            raise ValueError("filter requires a non-empty key and label")
        text = f"{category}: {label}" if category else label
        if key in self._chips:
            _, existing = self._chips[key]
            existing.setText(text)
            existing.setAccessibleName(self.tr("Remove {}").format(text))
            self._chips[key] = (text, existing)
            return
        chip = Button(text, variant="soft", size="sm", icon="close", parent=self)
        chip.setAccessibleName(self.tr("Remove {}").format(text))
        chip.clicked.connect(lambda _=False, k=key: self.remove_filter(k))
        self._chips[key] = (text, chip)
        self._layout.addWidget(chip)
        self._sync_visibility()

    def remove_filter(self, key: str) -> None:
        entry = self._chips.pop(key, None)
        if entry is None:
            return
        _, chip = entry
        chip.hide()
        chip.setParent(None)
        chip.deleteLater()
        self._sync_visibility()
        self.filter_removed.emit(key)

    def clear(self) -> None:
        if not self._chips:
            return
        for _, chip in self._chips.values():
            chip.hide()
            chip.setParent(None)
            chip.deleteLater()
        self._chips.clear()
        self._sync_visibility()
        self.cleared.emit()

    def _sync_visibility(self) -> None:
        count = len(self._chips)
        self._clear.setVisible(count >= 2)
        self.setVisible(count > 0)
