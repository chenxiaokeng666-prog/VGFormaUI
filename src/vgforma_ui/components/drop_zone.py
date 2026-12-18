"""DropZone: take files or folders by drag and drop, a file dialog or the clipboard."""
from __future__ import annotations

import os
from collections.abc import Iterable, Sequence

from PySide6.QtCore import QEvent, QMimeData, QObject, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QAccessible,
    QAccessibleAnnouncementEvent,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDropEvent,
    QGuiApplication,
    QImage,
    QKeySequence,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPen,
    QShortcut,
)
from PySide6.QtWidgets import QFileDialog, QFrame, QVBoxLayout, QWidget

from vgforma_ui.components._base import check_choice, set_props, themed
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.components.button import Button
from vgforma_ui.components.icons import themed_icon
from vgforma_ui.components.text import Text
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot

_BLANK = "\u00a0"


class FileDropTarget(QObject):
    """Accepts dropped files or folders on any widget without a visible DropZone.

        target = FileDropTarget(window, extensions=(".png", ".jpg"), max_items=40)
        target.paths_selected.connect(search_with)
    """

    paths_selected = Signal(list)
    paths_rejected = Signal(list)
    drag_changed = Signal(str)
    message_changed = Signal(str)

    def __init__(
        self,
        target: QWidget | None = None,
        *,
        accept: str = "files",
        extensions: Iterable[str] = (),
        max_items: int | None = None,
        parent: QObject | None = None,
    ) -> None:
        self._accept = check_choice("accept", accept, ("files", "folders"))
        self._extensions = _extensions(extensions)
        self._max = _check_max(max_items)
        super().__init__(parent if parent is not None else target)
        self._enabled = True
        self._drag = ""
        self._targets: list[QWidget] = []
        if target is not None:
            self.add_target(target)

    def add_target(self, widget: QWidget) -> None:
        if widget not in self._targets:
            self._targets.append(widget)
            widget.setAcceptDrops(True)
            widget.installEventFilter(self)

    def is_enabled(self) -> bool:
        return self._enabled

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = enabled
        if not enabled:
            self._set_drag("")

    def drag_state(self) -> str:
        return self._drag

    def fits(self, path: str) -> bool:
        if not path:
            return False
        if self._accept == "folders" or not self._extensions:
            return True
        return os.path.splitext(path)[1].lower() in self._extensions

    def exists(self, path: str) -> bool:
        return bool(path) and (os.path.isdir(path) if self._accept == "folders" else os.path.isfile(path))

    def why_not(self) -> str:
        if self._accept == "folders":
            return self.tr("Only folders can be added here.")
        if self._extensions:
            names = [extension.lstrip(".").upper() for extension in self._extensions]
            listed = names[0] if len(names) == 1 else self.tr("{} or {}").format(", ".join(names[:-1]), names[-1])
            return self.tr("Only {} files can be added here.").format(listed)
        return self.tr("Only files on this computer or a network drive can be added here.")

    def limit_message(self) -> str:
        if self._max == 1:
            return self.tr("Only one can be added at a time.")
        return self.tr("Only {} can be added at a time.").format(self._max)

    def take(self, paths: Sequence[str]) -> None:
        usable = [p for p in paths if self.fits(p) and self.exists(p)]
        rejected = [p for p in paths if p not in usable]
        over = usable[self._max:] if self._max is not None else []
        usable = usable[:len(usable) - len(over)]
        problem = self.why_not() if rejected else self.limit_message() if over else ""
        self.message_changed.emit(problem)
        if usable:
            self.paths_selected.emit(usable)
        if rejected or over:
            self.paths_rejected.emit(rejected + over)

    def _set_drag(self, state: str) -> None:
        if state != self._drag:
            self._drag = state
            self.drag_changed.emit(state)

    def handle_drag_enter(self, event: QDragEnterEvent) -> None:
        paths = _paths(event.mimeData())
        if not paths or not self._enabled:
            event.ignore()
            return
        if any(self.fits(p) for p in paths):
            self._set_drag("accept")
            event.acceptProposedAction()
        else:
            self._set_drag("refuse")
            self.message_changed.emit(self.why_not())
            event.setDropAction(Qt.DropAction.IgnoreAction)
            event.accept()

    def handle_drag_leave(self) -> None:
        if self._drag == "refuse":
            self.message_changed.emit("")
        self._set_drag("")

    def handle_drop(self, event: QDropEvent) -> None:
        self._set_drag("")
        paths = _paths(event.mimeData())
        if not paths or not self._enabled:
            event.ignore()
            return
        event.acceptProposedAction()
        self.take(paths)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched in self._targets:
            kind = event.type()
            if kind == QEvent.Type.DragEnter:
                self.handle_drag_enter(event)
                return event.isAccepted()
            if kind == QEvent.Type.DragMove and self._drag:
                if self._drag == "refuse":
                    event.setDropAction(Qt.DropAction.IgnoreAction)
                    event.accept()
                else:
                    event.acceptProposedAction()
                return True
            if kind == QEvent.Type.DragLeave and self._drag:
                self.handle_drag_leave()
                return True
            if kind == QEvent.Type.Drop:
                self.handle_drop(event)
                return event.isAccepted()
        return super().eventFilter(watched, event)


class _Glyph(QWidget):
    def __init__(self, name: str) -> None:
        themed_icon(name)  # raises for an unknown name
        super().__init__()
        self._name = name
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def paintEvent(self, event: QPaintEvent) -> None:
        t = control_tokens(self, "drop_zone")
        color = t.color("icon" if self.isEnabled() else "disabled_border")
        with QPainter(self) as painter:
            themed_icon(self._name, role=color).paint(painter, self.rect())


@styleable
class DropZone(QFrame):
    """An area that takes files or folders from the user.

        zone = DropZone("Drop photos here", message="PNG or JPG, up to 40 files",
                        extensions=(".png", ".jpg"), max_items=40)
        zone.paths_selected.connect(search_with)

    Dropping, choosing in the dialog and pasting all arrive as ``paths_selected``. Paths that do not fit ``accept``,
    ``extensions`` or ``max_items`` arrive as ``paths_rejected``, and the zone tells the user why.
    """

    paths_selected = Signal(list)
    paths_rejected = Signal(list)
    image_pasted = Signal(QImage)
    directory_changed = Signal(str)

    def __init__(
        self,
        title: str,
        parent: QWidget | None = None,
        *,
        message: str = "",
        button_text: str = "",
        icon: str = "upload",
        accept: str = "files",
        extensions: Iterable[str] = (),
        max_items: int | None = None,
        directory: str = "",
    ) -> None:
        if not title.strip():
            raise ValueError("title must not be empty")
        self._accept = check_choice("accept", accept, ("files", "folders"))
        self._extensions = _extensions(extensions)
        self._max = _check_max(max_items)
        glyph = _Glyph(icon)
        super().__init__(parent)
        self._glyph = glyph
        self._directory = directory
        self._message = message
        self._drag = ""  # "", "accept" or "refuse"
        self._targets: list[QObject] = []
        set_props(self, vgf="drop-zone")
        self.setAcceptDrops(True)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        centre = Qt.AlignmentFlag.AlignHCenter
        self._title = Text(title, variant="heading")
        self._title.setAlignment(centre)
        self._note = Text(message or _BLANK, variant="muted")
        self._note.setAlignment(centre)
        for label in (self._title, self._note):
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.button = Button(button_text or self.tr("Choose files"), variant="secondary")
        self.button.setAutoDefault(False)
        self.button.setAccessibleDescription(title)
        self.button.clicked.connect(self.open_dialog)

        layout = QVBoxLayout(self)
        layout.addStretch(1)
        layout.addWidget(glyph, 0, centre)
        layout.addWidget(self._title)
        layout.addWidget(self._note)
        layout.addWidget(self.button, 0, centre)
        layout.addStretch(1)

        shortcut = QShortcut(QKeySequence(QKeySequence.StandardKey.Paste), self)
        shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        shortcut.activated.connect(self.paste)
        self._apply_theme(themed(self))

    # ---- text and options ---------------------------------------------------------------------------------------
    def title(self) -> str:
        return self._title.text()

    def set_title(self, text: str) -> None:
        if not text.strip():
            raise ValueError("title must not be empty")
        self._title.setText(text)
        self.button.setAccessibleDescription(text)

    def message(self) -> str:
        """The message as currently shown, which after a refusal is the reason."""
        text = self._note.text()
        return "" if text == _BLANK else text

    def set_message(self, text: str) -> None:
        self._message = text
        self._show_message()

    def extensions(self) -> tuple[str, ...]:
        return self._extensions

    def set_extensions(self, values: Iterable[str]) -> None:
        self._extensions = _extensions(values)

    def max_items(self) -> int | None:
        return self._max

    def set_max_items(self, value: int | None) -> None:
        self._max = _check_max(value)

    def directory(self) -> str:
        return self._directory

    def set_directory(self, path: str) -> None:
        if path != self._directory:
            self._directory = path
            self.directory_changed.emit(path)

    def _show_message(self, problem: str = "", *, announce: bool = False) -> None:
        # An empty message keeps its line, so a refusal does not push the button down in the middle of a drag.
        self._note.setText(problem or self._message or _BLANK)
        self._note.set_variant("error" if problem else "muted")
        if problem and announce:
            event = QAccessibleAnnouncementEvent(self, problem)
            event.setPoliteness(QAccessible.AnnouncementPoliteness.Polite)
            QAccessible.updateAccessibility(event)

    # ---- taking paths -------------------------------------------------------------------------------------------
    def open_dialog(self) -> None:
        """Let the user pick files or a folder. Cancelling changes nothing."""
        if not self.isEnabled():
            return
        parent, title = self.window(), self._title.text()
        if self._accept == "folders":
            chosen = QFileDialog.getExistingDirectory(parent, title, self._directory)
            paths = [chosen] if chosen else []
        elif self._max == 1:
            chosen, _ = QFileDialog.getOpenFileName(parent, title, self._directory, self._filter())
            paths = [chosen] if chosen else []
        else:
            paths, _ = QFileDialog.getOpenFileNames(parent, title, self._directory, self._filter())
        if paths:
            self.set_directory(os.path.dirname(paths[0]))
            self._take(paths)

    def paste(self) -> bool:
        """Take files or a picture from the clipboard. Returns False if it held neither."""
        if not self.isEnabled():
            return False
        data = QGuiApplication.clipboard().mimeData()
        if data is None:
            return False
        if data.hasUrls():
            self._take(_paths(data))
            return True
        if data.hasImage() and self._accept == "files":
            image = QGuiApplication.clipboard().image()
            if not image.isNull():
                self._show_message()
                self.image_pasted.emit(image)
                return True
        return False

    def _filter(self) -> str:
        if not self._extensions:
            return ""
        patterns = " ".join(f"*{extension}" for extension in self._extensions)
        return self.tr("Accepted files ({})").format(patterns)

    def _fits(self, path: str) -> bool:
        """Whether the name alone rules this path out. Cheap enough to call while a drag is moving."""
        if not path:
            return False
        if self._accept == "folders" or not self._extensions:
            return True
        return os.path.splitext(path)[1].lower() in self._extensions

    def _exists(self, path: str) -> bool:
        return bool(path) and (os.path.isdir(path) if self._accept == "folders" else os.path.isfile(path))

    def _take(self, paths: Sequence[str]) -> None:
        usable = [p for p in paths if self._fits(p) and self._exists(p)]
        rejected = [p for p in paths if p not in usable]
        over = usable[self._max:] if self._max is not None else []
        usable = usable[:len(usable) - len(over)]
        problem = ""
        if rejected:
            problem = self._why_not()
        elif over:
            problem = self._limit()
        self._show_message(problem, announce=True)
        if usable:
            self.paths_selected.emit(usable)
        if rejected or over:
            self.paths_rejected.emit(rejected + over)

    def _why_not(self) -> str:
        if self._accept == "folders":
            return self.tr("Only folders can be added here.")
        if self._extensions:
            names = [extension.lstrip(".").upper() for extension in self._extensions]
            listed = names[0] if len(names) == 1 else self.tr("{} or {}").format(", ".join(names[:-1]), names[-1])
            return self.tr("Only {} files can be added here.").format(listed)
        return self.tr("Only files on this computer or a network drive can be added here.")

    def _limit(self) -> str:
        if self._max == 1:
            return self.tr("Only one can be added at a time.")
        return self.tr("Only {} can be added at a time.").format(self._max)

    # ---- drag and drop ------------------------------------------------------------------------------------------
    def add_drop_target(self, widget: QWidget) -> None:
        """Also take drops over ``widget``, such as the whole window. The zone shows the drag as if it were over it."""
        if widget not in self._targets:
            self._targets.append(widget)
            widget.setAcceptDrops(True)
            widget.installEventFilter(self)

    def _set_drag(self, state: str) -> None:
        if state != self._drag:
            self._drag = state
            self.update()

    def _drag_entered(self, event: QDragEnterEvent) -> None:
        paths = _paths(event.mimeData())
        if not paths or not self.isEnabled():
            event.ignore()
            return
        fitting = [p for p in paths if self._fits(p)]
        if fitting:
            self._set_drag("accept")
            event.acceptProposedAction()
        else:
            self._set_drag("refuse")
            self._show_message(self._why_not())
            # Accepted with no action: Qt shows the forbidden cursor and still tells us when the drag leaves.
            event.setDropAction(Qt.DropAction.IgnoreAction)
            event.accept()

    def _drag_left(self) -> None:
        if self._drag == "refuse":
            self._show_message()
        self._set_drag("")

    def _dropped(self, event: QDropEvent) -> None:
        self._set_drag("")
        paths = _paths(event.mimeData())
        if not paths or not self.isEnabled():
            event.ignore()
            return
        event.acceptProposedAction()
        self._take(paths)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        self._drag_entered(event)

    def dragMoveEvent(self, event) -> None:
        if self._drag == "refuse":
            event.setDropAction(Qt.DropAction.IgnoreAction)
            event.accept()
        else:
            super().dragMoveEvent(event)

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        self._drag_left()
        event.accept()

    def dropEvent(self, event: QDropEvent) -> None:
        self._dropped(event)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched in self._targets:
            kind = event.type()
            if kind == QEvent.Type.DragEnter:
                self._drag_entered(event)
                return event.isAccepted()
            if kind == QEvent.Type.DragMove and self._drag:
                if self._drag == "refuse":
                    event.setDropAction(Qt.DropAction.IgnoreAction)
                    event.accept()
                else:
                    event.acceptProposedAction()
                return True
            if kind == QEvent.Type.DragLeave and self._drag:
                self._drag_left()
                return True
            if kind == QEvent.Type.Drop:
                self._dropped(event)
                return event.isAccepted()
        return super().eventFilter(watched, event)

    # ---- click, state, paint ------------------------------------------------------------------------------------
    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        super().mouseReleaseEvent(event)
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.open_dialog()

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.EnabledChange:
            if self.isEnabled():
                self.setCursor(Qt.CursorShape.PointingHandCursor)
            else:
                self.unsetCursor()
            self.update()

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        t = control_tokens(self, "drop_zone", theme)
        pad = t.metric("padding")
        self.layout().setContentsMargins(pad, pad, pad, pad)
        self.layout().setSpacing(t.metric("gap"))
        self._glyph.setFixedSize(QSize(t.metric("icon_size"), t.metric("icon_size")))
        self._show_message()
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        t = control_tokens(self, "drop_zone", current_theme())
        enabled = self.isEnabled()
        width = t.metric("border_width")
        style = Qt.PenStyle.DashLine
        opacity = t.metric("tint_opacity")
        if not enabled:
            fill, edge, opacity = t.color("disabled_background"), t.color("disabled_border"), 0
        else:
            fill = t.color("background")
            edge = t.color("hover_border" if self.underMouse() else "border")
            if self._drag:
                edge = t.color("accent" if self._drag == "accept" else "danger")
                width, style = t.metric("active_width"), Qt.PenStyle.SolidLine
                opacity = t.metric("active_opacity") if self._drag == "accept" else 0
        half = width / 2
        box = QRectF(self.rect()).adjusted(half, half, -half, -half)
        radius = min(t.metric("radius"), box.height() / 2, box.width() / 2)
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(to_qcolor(fill))
            painter.drawRoundedRect(box, radius, radius)
            if opacity:
                tint = to_qcolor(t.color("accent"))
                tint.setAlphaF(opacity / 100)
                painter.setBrush(tint)
                painter.drawRoundedRect(box, radius, radius)
            if width:
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(to_qcolor(edge), width, style))
                painter.drawRoundedRect(box, radius, radius)


def _paths(data: QMimeData) -> list[str]:
    """Local paths in a drag or clipboard payload. Anything that is not a local file becomes "", to be refused."""
    if not data.hasUrls():
        return []
    return [os.path.normpath(url.toLocalFile()) if url.isLocalFile() else "" for url in data.urls()]


def _extensions(values: Iterable[str]) -> tuple[str, ...]:
    if isinstance(values, str):
        raise TypeError("extensions must be a sequence of strings, such as ('.png', '.jpg')")
    out = []
    for value in values:
        cleaned = value.strip().lower().lstrip(".")
        if not cleaned:
            raise ValueError(f"not a file extension: {value!r}")
        out.append(f".{cleaned}")
    return tuple(dict.fromkeys(out))


def _check_max(value: int | None) -> int | None:
    if value is None:
        return None
    if type(value) is not int:
        raise TypeError("max_items must be a whole number or None")
    if value < 1:
        raise ValueError(f"max_items must be at least 1; got {value}")
    return value
