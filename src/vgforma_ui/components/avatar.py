"""Avatar and UserCard: a picture or initials, and the signed-in user with an optional account menu."""
from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QFont, QFontMetrics, QImage, QKeyEvent, QPainter, QPainterPath, QPaintEvent, QPen, QPixmap
from PySide6.QtWidgets import QAbstractButton, QMenu, QSizePolicy, QWidget

from vgforma_ui.components._base import check_choice, set_props, themed
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.components.icons import themed_icon
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.tokens import SIZES, ThemeSnapshot

_SHAPES = ("circle", "rounded")


def _as_image(value: QImage | QPixmap | None) -> QImage | None:
    if value is None or value.isNull():
        return None
    return value.toImage() if isinstance(value, QPixmap) else QImage(value)


def _initials(name: str) -> str:
    words = [word for word in name.split() if word[0].isalnum()]
    if not words:
        return name.strip()[:1].upper()
    picked = words[:1] if len(words) == 1 else [words[0], words[-1]]
    return "".join(word[0] for word in picked).upper()


@styleable
class Avatar(QWidget):
    """A person or workspace picture. Without an image it shows initials from the name.

        Avatar("Alex Morgan", image=photo)
        Avatar("Grove", shape="rounded")     # an app or workspace logo
    """

    def __init__(
        self,
        name: str,
        parent: QWidget | None = None,
        *,
        image: QImage | QPixmap | None = None,
        size: str = "md",
        shape: str = "circle",
    ) -> None:
        if not name.strip():
            raise ValueError("name must not be empty: it is the avatar's accessible name")
        self._size = check_choice("size", size, SIZES)
        self._shape = check_choice("shape", shape, _SHAPES)
        super().__init__(parent)
        self._name = name
        self._image = _as_image(image)
        set_props(self, vgf="avatar")
        self.setAccessibleName(name)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._apply_theme(themed(self))

    def name(self) -> str:
        return self._name

    def set_name(self, name: str) -> None:
        if not name.strip():
            raise ValueError("name must not be empty: it is the avatar's accessible name")
        self._name = name
        self.setAccessibleName(name)
        self.update()

    def initials(self) -> str:
        return _initials(self._name)

    def image(self) -> QImage | None:
        return self._image

    def set_image(self, image: QImage | QPixmap | None) -> None:
        self._image = _as_image(image)
        self.update()

    def sizeHint(self) -> QSize:
        side = control_tokens(self, "avatar").metric(f"size_{self._size}")
        return QSize(side, side)

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        self.setFixedSize(self.sizeHint())
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        t = control_tokens(self, "avatar")
        box = QRectF(self.rect())
        path = QPainterPath()
        if self._shape == "circle":
            path.addEllipse(box)
        else:
            radius = min(t.metric("radius"), box.height() / 2)
            path.addRoundedRect(box, radius, radius)
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            if not self.isEnabled():
                painter.setOpacity(0.5)
            if self._image is not None:
                painter.setClipPath(path)
                side = min(self._image.width(), self._image.height())
                source = QRect((self._image.width() - side) // 2, (self._image.height() - side) // 2, side, side)
                painter.drawImage(box, self._image, QRectF(source))
            else:
                painter.fillPath(path, to_qcolor(t.color("background")))
                font = QFont(self.font())
                font.setPixelSize(max(8, round(box.height() * 0.4)))
                font.setWeight(QFont.Weight.DemiBold)
                painter.setFont(font)
                painter.setPen(to_qcolor(t.color("foreground")))
                painter.drawText(box, Qt.AlignmentFlag.AlignCenter, self.initials())


@styleable
class UserCard(QAbstractButton):
    """The signed-in user: avatar, name and a second line. With a menu, clicking it opens the menu above the card.

        UserCard("Alex Morgan", detail="alex@example.com", menu=account_menu)
    """

    def __init__(
        self,
        name: str,
        parent: QWidget | None = None,
        *,
        detail: str = "",
        image: QImage | QPixmap | None = None,
        menu: QMenu | None = None,
    ) -> None:
        avatar = Avatar(name, image=image)
        super().__init__(parent)
        self._avatar = avatar
        avatar.setParent(self)
        avatar.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._detail = detail
        self._menu = menu
        self._compact = False
        set_props(self, vgf="user-card")
        self.setText(name)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.clicked.connect(self._open_menu)
        self._describe()
        self._apply_theme(themed(self))

    def name(self) -> str:
        return self.text()

    def set_name(self, name: str) -> None:
        self._avatar.set_name(name)
        self.setText(name)
        self._describe()
        self.update()

    def detail(self) -> str:
        return self._detail

    def set_detail(self, detail: str) -> None:
        self._detail = detail
        self._describe()
        self.updateGeometry()
        self.update()

    def set_image(self, image: QImage | QPixmap | None) -> None:
        self._avatar.set_image(image)

    def menu(self) -> QMenu | None:
        return self._menu

    def set_menu(self, menu: QMenu | None) -> None:
        self._menu = menu
        self.update()

    def is_compact(self) -> bool:
        return self._compact

    def set_compact(self, compact: bool) -> None:
        """Show the avatar alone, for a narrow sidebar. A ``NavigationView`` calls this when it collapses."""
        if compact == self._compact:
            return
        self._compact = compact
        self.updateGeometry()
        self.update()

    def _describe(self) -> None:
        self.setAccessibleName(self.text())
        self.setAccessibleDescription(self._detail)
        self.setToolTip(f"{self.text()}\n{self._detail}" if self._detail else self.text())

    def _open_menu(self) -> None:
        menu = self._menu
        if menu is not None:
            menu.ensurePolished()
            size = menu.sizeHint()
            if not self._compact:
                corner = QPoint(0, -size.height())
            elif self.layoutDirection() == Qt.LayoutDirection.RightToLeft:
                corner = QPoint(-size.width(), self.height() - size.height())
            else:
                corner = QPoint(self.width(), self.height() - size.height())
            menu.popup(self.mapToGlobal(corner))

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and not event.isAutoRepeat():
            self.click()
            event.accept()
            return
        super().keyPressEvent(event)

    def _fonts(self) -> tuple[QFont, QFont]:
        t = control_tokens(self, "user_card")
        name, detail = QFont(self.font()), QFont(self.font())
        name.setPixelSize(t.metric("font_size"))
        name.setWeight(QFont.Weight.Medium)
        detail.setPixelSize(t.metric("detail_font_size"))
        return name, detail

    def sizeHint(self) -> QSize:
        t = control_tokens(self, "user_card")
        if self._compact:
            side = self._avatar.sizeHint().width() + 2 * t.metric("compact_padding")
            return QSize(side, side)
        name, detail = self._fonts()
        lines = QFontMetrics(name).height() + (QFontMetrics(detail).height() if self._detail else 0)
        avatar = self._avatar.sizeHint()
        height = max(avatar.height(), lines) + 2 * t.metric("padding")
        text = max(QFontMetrics(name).horizontalAdvance(self.text()),
                   QFontMetrics(detail).horizontalAdvance(self._detail))
        return QSize(avatar.width() + text + 2 * t.metric("padding") + t.metric("gap"), height)

    def minimumSizeHint(self) -> QSize:
        t = control_tokens(self, "user_card")
        if self._compact:
            return self.sizeHint()
        return QSize(self._avatar.sizeHint().width() + 2 * t.metric("padding"), self.sizeHint().height())

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        self.updateGeometry()
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        t = control_tokens(self, "user_card")
        pad, gap = t.metric("padding"), t.metric("gap")
        direction = self.layoutDirection()
        rtl = direction == Qt.LayoutDirection.RightToLeft
        avatar = self._avatar
        compact = self._compact
        left = (self.width() - avatar.width()) // 2 if compact else self.width() - pad - avatar.width() if rtl else pad
        avatar.move(left, (self.height() - avatar.height()) // 2)
        enabled = self.isEnabled()
        width = t.metric("border_width")
        color, edge = t.color("background"), t.color("border")
        if enabled and (self.underMouse() or self.isDown()):
            color = t.color("hover")
        if self.hasFocus():
            width, edge = t.metric("focus_width"), t.color("focus")
        bounds = QRectF(self.rect())
        if compact:  # a square around the avatar, drawn only when it has something to say
            side = min(bounds.width(), bounds.height())
            bounds = QRectF((bounds.width() - side) / 2, (bounds.height() - side) / 2, side, side)
            if not self.hasFocus():
                width = 0
        box = bounds.adjusted(width / 2, width / 2, -width / 2, -width / 2)
        radius = min(t.metric("radius"), box.height() / 2)
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(QPen(to_qcolor(edge), width) if width else Qt.PenStyle.NoPen)
            idle = compact and color == t.color("background")
            painter.setBrush(Qt.BrushStyle.NoBrush if idle else to_qcolor(color))
            painter.drawRoundedRect(box, radius, radius)
            if compact:
                return
            glyph = t.metric("font_size") + 2 if self._menu is not None else 0
            start = pad + avatar.width() + gap
            room = max(0, self.width() - start - pad - (glyph + gap if glyph else 0))
            name_font, detail_font = self._fonts()
            name_h = QFontMetrics(name_font).height()
            detail_h = QFontMetrics(detail_font).height() if self._detail else 0
            top = (self.height() - name_h - detail_h) // 2
            align = _align(direction)
            ink = "foreground" if enabled else "disabled_foreground"
            lines = [(self.text(), name_font, ink, top, name_h)]
            if self._detail:
                lines.append((self._detail, detail_font, "detail" if enabled else ink, top + name_h, detail_h))
            for text, font, role, y, height in lines:
                rect = QRect(self.width() - start - room if rtl else start, y, room, height)
                painter.setFont(font)
                painter.setPen(to_qcolor(t.color(role)))
                shown = QFontMetrics(font).elidedText(text, Qt.TextElideMode.ElideRight, room)
                painter.drawText(rect, align | Qt.AlignmentFlag.AlignVCenter, shown)
            if glyph:
                x = pad if rtl else self.width() - pad - glyph
                themed_icon("more", role=t.color("icon")).paint(painter, QRect(x, (self.height() - glyph) // 2,
                                                                              glyph, glyph))


def _align(direction: Qt.LayoutDirection) -> Qt.AlignmentFlag:
    if direction == Qt.LayoutDirection.RightToLeft:
        return Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute
    return Qt.AlignmentFlag.AlignLeft
