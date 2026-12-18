"""PathInput, FilePicker and FolderPicker: single-line path entry with a system browse dialog."""
from __future__ import annotations

import os

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QWidget

from vgforma_ui.components._base import check_choice, themed
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components.button import Button
from vgforma_ui.components.text_input import TextInput
from vgforma_ui.theme.tokens import SIZES, ThemeSnapshot


@styleable
class PathInput(QWidget):
    """Single-line path field paired with a Browse button.

        picker = FolderPicker(placeholder="Choose library folder")
        picker.path_changed.connect(add_folder)
    """

    path_changed = Signal(str)
    error_changed = Signal(str)

    def __init__(
        self,
        path: str = "",
        parent: QWidget | None = None,
        *,
        mode: str = "file",
        filter: str = "",
        dialog_title: str = "",
        button_text: str = "",
        placeholder: str = "",
        must_exist: bool = False,
        size: str = "md",
    ) -> None:
        super().__init__(parent)
        self._mode = check_choice("mode", mode, ("file", "save", "folder"))
        self._size = check_choice("size", size, SIZES)
        self._filter = filter
        self._dialog_title = dialog_title
        self._must_exist = must_exist

        self._input = TextInput(path, placeholder=placeholder, clearable=True, size=self._size, parent=self)
        self._input.editingFinished.connect(self._commit_text)
        self._input.error_changed.connect(self.error_changed)
        self.setFocusProxy(self._input)

        label = button_text or self.tr("Browse…")
        self._button = Button(label, variant="secondary", size=self._size, icon="folder", parent=self)
        self._button.clicked.connect(self.browse)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        layout.addWidget(self._input, 1)
        layout.addWidget(self._button)

        self._apply_theme(themed(self))

    def path(self) -> str:
        return self._input.text().strip()

    def set_path(self, path: str) -> None:
        self._input.setText(path)
        self._validate()

    def error(self) -> str:
        return self._input.error()

    def set_error(self, message: str | None) -> None:
        self._input.set_error(message)

    def is_read_only(self) -> bool:
        return self._input.isReadOnly()

    def set_read_only(self, read_only: bool) -> None:
        ro = bool(read_only)
        self._input.setReadOnly(ro)
        self._button.setEnabled(not ro)

    def text_input(self) -> TextInput:
        return self._input

    def browse(self) -> str:
        """Open the system file or folder dialog and update the path if accepted."""
        start = self.path()
        if start and os.path.isfile(start):
            start = os.path.dirname(start)
        if self._mode == "folder":
            title = self._dialog_title or self.tr("Choose folder")
            chosen = QFileDialog.getExistingDirectory(self, title, start)
        elif self._mode == "save":
            title = self._dialog_title or self.tr("Save file")
            chosen, _ = QFileDialog.getSaveFileName(self, title, start, self._filter)
        else:
            title = self._dialog_title or self.tr("Choose file")
            chosen, _ = QFileDialog.getOpenFileName(self, title, start, self._filter)
        if chosen:
            self._input.setText(chosen)
            self._validate()
            self.path_changed.emit(chosen)
        return chosen

    def _validate(self) -> None:
        value = self.path()
        if not self._must_exist or not value:
            self._input.set_error("")
            return
        exists = os.path.isdir(value) if self._mode == "folder" else os.path.isfile(value)
        if exists:
            self._input.set_error("")
        else:
            msg = self.tr("Folder does not exist.") if self._mode == "folder" else self.tr("File does not exist.")
            self._input.set_error(msg)

    def _commit_text(self) -> None:
        self._validate()
        self.path_changed.emit(self.path())

    def _apply_theme(self, t: ThemeSnapshot) -> None:
        pass


class FilePicker(PathInput):
    """Convenience PathInput preconfigured for picking an existing file."""

    def __init__(self, path: str = "", parent: QWidget | None = None, **kwargs: object) -> None:
        kwargs.setdefault("mode", "file")
        super().__init__(path, parent, **kwargs)  # type: ignore[arg-type]


class FolderPicker(PathInput):
    """Convenience PathInput preconfigured for picking a folder."""

    def __init__(self, path: str = "", parent: QWidget | None = None, **kwargs: object) -> None:
        kwargs.setdefault("mode", "folder")
        super().__init__(path, parent, **kwargs)  # type: ignore[arg-type]
