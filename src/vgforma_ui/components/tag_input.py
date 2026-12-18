"""TagInput: flow of removable tag chips paired with an inline text field."""
from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QWidget

from vgforma_ui.components._base import set_props
from vgforma_ui.components.button import Button
from vgforma_ui.components.text_input import TextInput
from vgforma_ui.layouts.flow import FlowLayout


class TagInput(QWidget):
    """Tag chip editor adding tags on Enter or comma and removing on Backspace or chip click.

        tags = TagInput(["ring", "gold"])
        tags.tags_changed.connect(save_tags)
    """

    tags_changed = Signal(list)

    def __init__(
        self,
        tags: Sequence[str] = (),
        parent: QWidget | None = None,
        *,
        placeholder: str = "",
        max_tags: int | None = None,
    ) -> None:
        super().__init__(parent)
        set_props(self, vgf="tag-input")
        self._max = max_tags
        self._tags: list[str] = []
        self._chips: dict[str, Button] = {}
        self._layout = FlowLayout(self, gap=6)

        self._input = TextInput(placeholder=placeholder or self.tr("Add tag…"), size="sm", parent=self)
        self._input.setMinimumWidth(120)
        self._input.installEventFilter(self)
        self._input.textEdited.connect(self._on_edited)
        self._layout.addWidget(self._input)
        self.setFocusProxy(self._input)

        if tags:
            self.set_tags(tags)

    def tags(self) -> list[str]:
        return list(self._tags)

    def set_tags(self, tags: Sequence[str]) -> None:
        """Replace tags programmatically without emitting :attr:`tags_changed`."""
        for chip in self._chips.values():
            chip.hide()
            chip.setParent(None)
            chip.deleteLater()
        self._chips.clear()
        self._tags.clear()
        for tag in tags:
            self._append_chip(str(tag).strip())

    def add_tag(self, tag: str) -> bool:
        cleaned = tag.strip()
        if not cleaned or cleaned in self._tags:
            return False
        if self._max is not None and len(self._tags) >= self._max:
            return False
        self._append_chip(cleaned)
        self.tags_changed.emit(self.tags())
        return True

    def remove_tag(self, tag: str) -> bool:
        if tag not in self._tags:
            return False
        self._tags.remove(tag)
        chip = self._chips.pop(tag)
        chip.hide()
        chip.setParent(None)
        chip.deleteLater()
        self.tags_changed.emit(self.tags())
        return True

    def _append_chip(self, tag: str) -> None:
        if not tag or tag in self._tags:
            return
        if self._max is not None and len(self._tags) >= self._max:
            return
        self._tags.append(tag)
        chip = Button(tag, variant="soft", size="sm", icon="close", parent=self)
        chip.setAccessibleName(self.tr("Remove {}").format(tag))
        chip.clicked.connect(lambda _=False, t=tag: self.remove_tag(t))
        self._chips[tag] = chip
        # Rebuild order so the text input stays last in the flow.
        self._input.setParent(None)
        self._layout.addWidget(chip)
        self._layout.addWidget(self._input)

    def _on_edited(self, text: str) -> None:
        if "," in text:
            parts = [p.strip() for p in text.split(",")]
            for part in parts[:-1]:
                self.add_tag(part)
            self._input.setText(parts[-1])

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self._input and event.type() == QEvent.Type.KeyPress and isinstance(event, QKeyEvent):
            code = event.key()
            if code in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                if self.add_tag(self._input.text()):
                    self._input.clear()
                return True
            if code == Qt.Key.Key_Backspace and not self._input.text() and self._tags:
                self.remove_tag(self._tags[-1])
                return True
        return super().eventFilter(watched, event)
