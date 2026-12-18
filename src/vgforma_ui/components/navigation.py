"""A page stack with stable route keys, collapsible navigation and pinned footer items."""
from __future__ import annotations

from dataclasses import dataclass

import shiboken6
from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QObject,
    QPointF,
    QRect,
    QRectF,
    QSignalBlocker,
    QSize,
    Qt,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import (
    QFocusEvent,
    QFont,
    QFontMetrics,
    QHideEvent,
    QIcon,
    QKeyEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QResizeEvent,
)
from PySide6.QtWidgets import (
    QApplication,
    QBoxLayout,
    QButtonGroup,
    QGraphicsOpacityEffect,
    QLayout,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QStyle,
    QStyleOptionToolButton,
    QStylePainter,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from vgforma_ui.components._base import (
    check_choice,
    has_focus_visible,
    mark_scrollbars,
    set_props,
    themed,
    track_focus_visible,
)
from vgforma_ui.components._styleable import styleable
from vgforma_ui.components._styleable import tokens as control_tokens
from vgforma_ui.components.icons import IconButton, themed_icon
from vgforma_ui.components.text import Text
from vgforma_ui.layouts.boxes import Column, Row
from vgforma_ui.theme.colors import to_qcolor
from vgforma_ui.theme.manager import current_theme
from vgforma_ui.theme.tokens import ThemeSnapshot

_STATUS_TONES = ("accent", "info", "success", "warning", "danger")


def _reveal(widget: QWidget) -> None:
    """Scroll a row that just took focus into view; Qt only does this for focus that arrives by Tab."""
    parent = widget.parentWidget()
    while parent is not None:
        if isinstance(parent, QScrollArea):
            parent.ensureWidgetVisible(widget, 0, 0)
            return
        parent = parent.parentWidget()


class _RouteButton(QToolButton):
    """A checkable route. Qt draws the frame; the icon, label, trailing content and selection marker are painted
    here so the icon gap is a token and the marker can animate."""

    def __init__(self) -> None:
        super().__init__()
        self._marker = 0.0
        self._icon_name: str | None = None
        self._trailing_text = ""
        self._trailing_widget: QWidget | None = None
        self._trailing_label = ""
        self._reserve = ""
        self._status_tone = ""
        self._status_label = ""
        self._animation = QVariantAnimation(self)
        self._animation.valueChanged.connect(self._set_marker)
        self.toggled.connect(self._selection_changed)
        track_focus_visible(self, repolish_on_change=True)

    def _set_marker(self, value: object) -> None:
        self._marker = float(value)
        self.update()

    def _selection_changed(self, checked: bool) -> None:
        t = current_theme()
        duration = control_tokens(self, "navigation_view", t).metric("motion")
        self._animation.stop()
        target = 1.0 if checked else 0.0
        if not checked or not duration or not self.isVisible():
            self._set_marker(target)
            return
        self._animation.setDuration(duration)
        self._animation.setEasingCurve(getattr(QEasingCurve.Type, t.easing))
        self._animation.setStartValue(self._marker)
        self._animation.setEndValue(target)
        self._animation.start()

    def hideEvent(self, event: QHideEvent) -> None:
        self._animation.stop()
        self._set_marker(1.0 if self.isChecked() else 0.0)
        super().hideEvent(event)

    # ---- trailing content ---------------------------------------------------------------------------------------
    def set_trailing(self, content: str | QWidget | None, reserve: str, label: str) -> None:
        old = self._trailing_widget
        if old is not None and old is not content:
            old.hide()
            old.setParent(None)
            old.deleteLater()
        self._trailing_widget = content if isinstance(content, QWidget) else None
        self._trailing_text = content if isinstance(content, str) else ""
        self._reserve = reserve
        spoken = label or self._trailing_text
        widget = self._trailing_widget
        if widget is not None:
            if not spoken:
                spoken = widget.accessibleName() or (widget.text() if hasattr(widget, "text") else "")
            widget.setParent(self)
            for part in (widget, *widget.findChildren(QWidget)):
                part.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._trailing_label = spoken
        self._trailing_changed()

    def set_status(self, label: str, tone: str) -> None:
        self._status_label, self._status_tone = label, tone
        self._trailing_changed()

    def _trailing_changed(self) -> None:
        spoken = [part for part in (self._trailing_label, self._status_label) if part]
        self.setAccessibleDescription(", ".join(spoken))
        self.updateGeometry()
        self.place_trailing()
        self.update()

    def _trailing_font(self) -> QFont:
        font = QFont(self.font())
        font.setPixelSize(control_tokens(self, "navigation_view").metric("trailing_font_size"))
        return font

    def _content_width(self) -> int:
        if self._trailing_widget is not None:
            width = self._trailing_widget.sizeHint().width()
        elif self._trailing_text:
            width = QFontMetrics(self._trailing_font()).horizontalAdvance(self._trailing_text)
        else:
            width = 0
        if self._reserve:
            width = max(width, QFontMetrics(self._trailing_font()).horizontalAdvance(self._reserve))
        return width

    def trailing_width(self) -> int:
        """Room taken at the end of the row, including the gap before it."""
        if self.toolButtonStyle() == Qt.ToolButtonStyle.ToolButtonIconOnly:
            return 0
        t = control_tokens(self, "navigation_view")
        width = self._content_width()
        if self._status_tone:
            width += t.metric("dot_size") + (t.metric("trailing_gap") if width else 0)
        return width + t.metric("trailing_gap") if width else 0

    def _dot_room(self) -> int:
        if not self._status_tone:
            return 0
        t = control_tokens(self, "navigation_view")
        return t.metric("dot_size") + (t.metric("trailing_gap") if self._content_width() else 0)

    def place_trailing(self) -> None:
        widget = self._trailing_widget
        if widget is None:
            return
        shown = self.toolButtonStyle() != Qt.ToolButtonStyle.ToolButtonIconOnly
        widget.setVisible(shown)
        t = control_tokens(self, "navigation_view")
        size = widget.sizeHint()
        right = self.width() - t.metric("focus_width") - t.metric("route_padding") - self._dot_room()
        rect = QRect(right - size.width(), (self.height() - size.height()) // 2, size.width(), size.height())
        widget.setGeometry(QStyle.visualRect(self.layoutDirection(), self.rect(), rect))

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self.place_trailing()

    def event(self, event: QEvent) -> bool:
        if event.type() == QEvent.Type.LayoutRequest and self._trailing_widget is not None:
            self.updateGeometry()
            self.place_trailing()
        return super().event(event)

    # ---- size and paint -----------------------------------------------------------------------------------------
    def sizeHint(self) -> QSize:
        t = control_tokens(self, "navigation_view")
        inset = 2 * (t.metric("focus_width") + t.metric("route_padding"))
        width = self.iconSize().width() + inset
        if self.toolButtonStyle() != Qt.ToolButtonStyle.ToolButtonIconOnly:
            width += t.metric("route_icon_gap") + QFontMetrics(self.font()).horizontalAdvance(self.text())
            width += self.trailing_width()
        return QSize(width, max(t.metric("route_height"), super().sizeHint().height()))

    def minimumSizeHint(self) -> QSize:
        hint = self.sizeHint()
        trailing = self.trailing_width()
        if trailing:  # the label elides, so trailing content is never pushed out of the sidebar
            t = control_tokens(self, "navigation_view")
            inset = 2 * (t.metric("focus_width") + t.metric("route_padding"))
            least = self.iconSize().width() + inset + t.metric("route_icon_gap") + trailing + t.metric("indent")
            hint.setWidth(min(hint.width(), least))
        return hint

    def focusInEvent(self, event: QFocusEvent) -> None:
        super().focusInEvent(event)
        _reveal(self)

    def paintEvent(self, event: QPaintEvent) -> None:
        t = control_tokens(self, "navigation_view")
        option = QStyleOptionToolButton()
        self.initStyleOption(option)
        option.text = ""
        option.icon = QIcon()
        painter = QStylePainter(self)
        painter.drawComplexControl(QStyle.ComplexControl.CC_ToolButton, option)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        size = self.iconSize()
        top = (self.height() - size.height()) // 2
        icon_only = self.toolButtonStyle() == Qt.ToolButtonStyle.ToolButtonIconOnly
        inset = t.metric("focus_width") + t.metric("route_padding")
        direction = self.layoutDirection()
        rtl = direction == Qt.LayoutDirection.RightToLeft
        left = (self.width() - size.width()) // 2 if icon_only else inset
        icon_rect = QStyle.visualRect(direction, self.rect(), QRect(left, top, size.width(), size.height()))
        enabled = self.isEnabled()
        mode = QIcon.Mode.Normal if enabled else QIcon.Mode.Disabled
        if self._icon_name is not None:
            if not enabled:
                icon_role = t.color("disabled_foreground")
            elif self.isChecked():
                icon_role = t.color("selected_foreground")
            elif t.color("foreground") != current_theme().control("navigation_view").color("foreground"):
                icon_role = t.color("foreground")
            else:
                icon_role = t.color("icon")
            themed_icon(self._icon_name, role=icon_role).paint(painter, icon_rect)
        else:
            self.icon().paint(painter, icon_rect, Qt.AlignmentFlag.AlignCenter, mode)
        if not icon_only:
            start = inset + size.width() + t.metric("route_icon_gap")
            room = max(0, self.width() - start - inset - self.trailing_width())
            text_rect = QStyle.visualRect(direction, self.rect(), QRect(start, 0, room, self.height()))
            role = "selected_foreground" if self.isChecked() else "foreground"
            painter.setPen(to_qcolor(t.color(role if enabled else "disabled_foreground")))
            label = painter.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight, text_rect.width())
            align = QStyle.visualAlignment(direction, Qt.AlignmentFlag.AlignLeft)
            painter.drawText(text_rect, align | Qt.AlignmentFlag.AlignVCenter, label)
            end = self.width() - inset - self._dot_room()
            if self._trailing_text:
                width = self._content_width()
                rect = QStyle.visualRect(direction, self.rect(), QRect(end - width, 0, width, self.height()))
                painter.save()
                painter.setFont(self._trailing_font())
                role = "selected_foreground" if self.isChecked() else "trailing"
                painter.setPen(to_qcolor(t.color(role if enabled else "disabled_foreground")))
                align = QStyle.visualAlignment(direction, Qt.AlignmentFlag.AlignRight)
                painter.drawText(rect, align | Qt.AlignmentFlag.AlignVCenter, self._trailing_text)
                painter.restore()
        if self._status_tone:
            dot = t.metric("dot_size")
            if icon_only:
                rect = QRect(left + size.width() - dot // 2, top - dot // 2, dot, dot)
            else:
                rect = QRect(self.width() - inset - dot, (self.height() - dot) // 2, dot, dot)
            painter.setPen(Qt.PenStyle.NoPen)
            color = t.color("disabled_foreground")
            if enabled:
                color = control_tokens(self, "badge").color(self._status_tone)
            painter.setBrush(to_qcolor(color))
            painter.drawEllipse(QStyle.visualRect(direction, self.rect(), rect))

        width = t.metric("indicator_width")
        if self._marker > 0 and width:
            height = self.height() / 2 * self._marker
            x = self.width() - width if rtl else 0
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(to_qcolor(t.color("selected_indicator")))
            painter.drawRoundedRect(QRectF(x, (self.height() - height) / 2, width, height), width / 2, width / 2)


class _Disclosure(QToolButton):
    """A fold control: a chevron on its own (beside a route) or a section title with a chevron."""

    def __init__(self, text: str = "") -> None:
        super().__init__()
        self.setText(text)
        self.setCheckable(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        track_focus_visible(self)

    def sizeHint(self) -> QSize:
        t = control_tokens(self, "navigation_view")
        height = t.metric("route_height")
        if not self.text():
            return QSize(height, height)
        width = QFontMetrics(self._font()).horizontalAdvance(self.text())
        return QSize(width + 2 * (t.metric("focus_width") + t.metric("route_padding")) + t.metric("chevron_size")
                     + t.metric("trailing_gap"), height)

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    def _font(self) -> QFont:
        font = QFont(self.font())
        font.setPixelSize(control_tokens(self, "navigation_view").metric("trailing_font_size"))
        return font

    def focusInEvent(self, event: QFocusEvent) -> None:
        super().focusInEvent(event)
        _reveal(self)

    def paintEvent(self, event: QPaintEvent) -> None:
        t = control_tokens(self, "navigation_view")
        direction = self.layoutDirection()
        rtl = direction == Qt.LayoutDirection.RightToLeft
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            ring = t.metric("focus_width")
            radius = t.metric("route_radius")
            box = QRectF(self.rect()).adjusted(ring / 2, ring / 2, -ring / 2, -ring / 2)
            radius = min(radius, box.height() / 2)
            if self.underMouse() and self.isEnabled():
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(to_qcolor(t.color("hover")))
                painter.drawRoundedRect(box, radius, radius)
            if has_focus_visible(self) and ring:
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(to_qcolor(t.color("focus")), ring))
                painter.drawRoundedRect(box, radius, radius)
            size = t.metric("chevron_size")
            name = "chevron-down" if self.isChecked() else ("chevron-left" if rtl else "chevron-right")
            if self.text():
                painter.setFont(self._font())
                inset = ring + t.metric("route_padding")
                width = painter.fontMetrics().horizontalAdvance(self.text())
                rect = QStyle.visualRect(direction, self.rect(), QRect(inset, 0, width, self.height()))
                painter.setPen(to_qcolor(t.color("section")))
                painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.text())
                x = inset + width + t.metric("trailing_gap")
            else:
                x = (self.width() - size) // 2
            rect = QStyle.visualRect(direction, self.rect(), QRect(x, (self.height() - size) // 2, size, size))
            themed_icon(name, role=t.color("section")).paint(painter, rect)


class _Branch(QWidget):
    """The children of a route, indented, with optional lines joining them to it."""

    def __init__(self, nav: NavigationView) -> None:
        super().__init__()
        self._nav = nav
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)

    def sync(self) -> None:
        t = control_tokens(self, "navigation_view")
        indent = 0 if self._nav.is_compact() else t.metric("indent")
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        self.layout().setContentsMargins(0 if rtl else indent, 0, indent if rtl else 0, 0)
        self.layout().setSpacing(t.metric("route_gap"))
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        if not self._nav.branch_lines() or self._nav.is_compact():
            return
        t = control_tokens(self, "navigation_view")
        box = self.layout()
        row_height = t.metric("route_height")
        centres = []
        for index in range(box.count()):
            widget = box.itemAt(index).widget()
            if widget is not None and widget.isVisible() and not isinstance(widget, _Branch):
                centres.append(widget.y() + min(widget.height(), row_height) / 2)
        if not centres:
            return
        indent = t.metric("indent")
        x = indent * 0.4
        end = indent - 2.0
        radius = min(t.metric("branch_radius"), end - x)
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft

        def at(px: float, py: float) -> QPointF:
            return QPointF(self.width() - px if rtl else px, py)

        path = QPainterPath()
        path.moveTo(at(x, 0))
        path.lineTo(at(x, centres[-1] - radius))
        for y in centres:
            path.moveTo(at(x, y - radius))
            path.quadTo(at(x, y), at(x + radius, y))
            path.lineTo(at(end, y))
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(QPen(to_qcolor(t.color("branch")), 1))
            painter.drawPath(path)


@dataclass
class _Route:
    button: _RouteButton
    row: QWidget  # the button itself, or the row holding it and its chevron
    parent: str | None
    section: str | None
    footer: bool
    disclosure: _Disclosure | None
    branch: _Branch | None = None


@dataclass
class _Section:
    header: QWidget
    body: Column | None  # only for a collapsible section



@styleable
class NavigationView(QWidget):
    """Own the pages once added. Route keys stay independent of labels and ordering.

    Beyond icon and label, a sidebar can have counts or badges on its rows (``trailing``), status dots
    (:meth:`set_status`), collapsible sections, nested routes (``parent=``) and the app's own widgets in the header,
    between routes and in the footer. With ``auto_compact_width``, the sidebar collapses when the view is
    narrower than that many logical pixels. The toggle takes precedence until reset_compact_preference().
    """

    route_changed = Signal(str)
    compact_changed = Signal(bool)

    def __init__(self, parent: QWidget | None = None, *, title: str = "",
                 auto_compact_width: int | None = None) -> None:
        if auto_compact_width is not None and (type(auto_compact_width) is not int or auto_compact_width < 1):
            raise ValueError("auto_compact_width must be a positive whole number of logical pixels or None")
        super().__init__(parent)
        set_props(self, vgf="navigation")
        self.stack = QStackedWidget()
        self._keys: list[str] = []
        self._routes: dict[str, _Route] = {}
        self._sections: dict[str, _Section] = {}
        self._section: str | None = None
        self._group = QButtonGroup(self)
        self._labels: list[QWidget] = []
        self._adaptive: list[QWidget] = []
        self._pairs: list[QWidget] = []
        self._compact = False
        self._auto_compact_width = auto_compact_width
        self._compact_preference: bool | None = None
        self._branch_lines = False
        self._custom_header: QWidget | None = None
        self._width: int | None = None
        self.toggle = IconButton("menu", self.tr("Collapse navigation"))
        self.toggle.defaultAction().setCheckable(True)
        self.toggle.toggled.connect(self.set_compact)
        self._links = Column(gap=1)
        self._links.box().setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll = QScrollArea()
        set_props(scroll, vgf="navigation-scroll")
        mark_scrollbars(scroll)
        scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # its rows are the Tab stops; the container has nothing to say
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(self._links)
        scroll.viewport().setAutoFillBackground(False)
        self._links.setAutoFillBackground(False)
        brand = Text(title, variant="heading")
        set_props(brand, vgf_navigation_label="title")
        self._labels.append(brand)
        self._header = Row(self.toggle, brand, align="center")
        self._sidebar = Column(self._header, gap=2)
        set_props(self._sidebar, vgf="navigation-sidebar")
        self._sidebar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self._sidebar.add(scroll, 1)
        self._body = Row(self._sidebar, gap=6)
        self._body.add(self.stack, 1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._body)
        if auto_compact_width is not None:
            layout.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
            self._body.box().setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
            self.stack.layout().setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
            policy = self.stack.sizePolicy()
            policy.setHorizontalPolicy(QSizePolicy.Policy.Ignored)
            self.stack.setSizePolicy(policy)
        self._group.idClicked.connect(self.stack.setCurrentIndex)
        self.stack.currentChanged.connect(self._changed)
        self._sidebar_anim = QVariantAnimation(self)
        self._sidebar_anim.valueChanged.connect(lambda v: self._sidebar.setFixedWidth(int(v)))
        self._page_transition = True
        self._page_anim = QVariantAnimation(self)
        self._page_anim.valueChanged.connect(self._on_page_fade)
        self._page_anim.finished.connect(self._on_page_fade_done)
        self._fade_widget: QWidget | None = None
        self._apply_theme(themed(self))

    # ---- building -----------------------------------------------------------------------------------------------
    def add_section(self, title: str, *, collapsible: bool = False, expanded: bool = True) -> None:
        """Start a titled group. Routes and widgets added from now on belong to it."""
        if title in self._sections:
            raise ValueError(f"a section called {title!r} already exists")
        if collapsible:
            header: QWidget = _Disclosure(title)
            header.setChecked(expanded)
            header.setAccessibleName(title)
            header.clicked.connect(lambda checked, name=title: self.set_section_expanded(name, checked))
            holder = Row(header, gap=0)
            holder.box().addStretch(1)
            body = Column(gap=1)
            self._links.add(holder)
            self._links.add(body)
            body.setVisible(expanded or self._compact)
            self._labels.append(holder)
            self._sections[title] = _Section(header, body)
            holder.setVisible(not self._compact)
        else:
            header = Text(title, variant="caption")
            set_props(header, vgf_navigation_label="section")
            self._links.add(header)
            self._labels.append(header)
            self._sections[title] = _Section(header, None)
            header.setVisible(not self._compact)
        self._section = title
        self._apply_theme(current_theme())

    def _target(self) -> Column:
        section = self._sections.get(self._section) if self._section is not None else None
        return section.body if section is not None and section.body is not None else self._links

    def add_page(
        self, key: str, label: str, page: QWidget, *, icon: str | QIcon, footer: bool = False,
        trailing: str | QWidget | None = None, reserve: str = "", parent: str | None = None,
        disclosure: bool = False, beside: bool = False,
    ) -> None:
        if not key.strip() or key in self._keys or not label.strip() or self.stack.indexOf(page) >= 0:
            raise ValueError("Each page requires a unique key, visible label and distinct widget")
        image = themed_icon(icon, role="navigation_view.icon") if isinstance(icon, str) else icon
        if image.isNull():
            raise ValueError("A navigation page requires an icon")
        if parent is not None and (parent not in self._routes or self._routes[parent].footer or footer):
            raise ValueError(f"parent must be the key of a route in the list; got {parent!r}")
        previous = self._routes[self._keys[-1]] if self._keys else None
        if beside and (footer or parent is not None or disclosure or previous is None or previous.footer
                       or previous.parent is not None or previous.disclosure is not None):
            raise ValueError("beside needs an ordinary route in the list, added just before, to sit next to")
        button = _RouteButton()
        button._icon_name = icon if isinstance(icon, str) else None
        set_props(button, vgf="route")
        button.setToolButtonStyle(self._button_style())
        button.setText(label)
        button.setAccessibleName(label)
        button.setToolTip(label)
        button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        button.installEventFilter(self)
        button.setIcon(image)
        button.setCheckable(True)

        row: QWidget = button
        chevron = None
        if disclosure:
            chevron = _Disclosure()
            chevron.setChecked(True)
            chevron.clicked.connect(lambda checked, k=key: self.set_expanded(k, checked))
            row = Row(button, chevron, gap=0, align="center")
            row.box().setStretch(0, 1)
        if beside:
            self._pair_with(previous, button)
        elif footer:
            self._sidebar.add(row)
        elif parent is not None:
            self._branch_of(parent).layout().addWidget(row)
        else:
            self._target().add(row)

        section = self._routes[parent].section if parent is not None else (None if footer else self._section)
        self._routes[key] = _Route(button, row, parent, section, footer, chevron)
        self._group.addButton(button, len(self._keys))
        self._keys.append(key)
        self._size_button(button)
        if chevron is not None:
            self._name_disclosure(key)
        if trailing is not None or reserve:
            self.set_trailing(key, trailing, reserve=reserve)
        self.stack.addWidget(page)
        self._sync_branches()

    def _pair_with(self, previous: _Route, button: _RouteButton) -> None:
        holder = previous.row.parentWidget()
        if holder not in self._pairs:
            pair = QWidget()
            box = QBoxLayout(QBoxLayout.Direction.LeftToRight, pair)
            box.setContentsMargins(0, 0, 0, 0)
            outer = self._container_of(previous).box()
            index = outer.indexOf(previous.row)
            box.addWidget(previous.row)
            outer.insertWidget(index, pair)
            self._pairs.append(pair)
            holder = pair
        holder.layout().addWidget(button)
        self._sync_pairs()

    def _container_of(self, route: _Route) -> Column:
        section = self._sections.get(route.section) if route.section is not None else None
        return section.body if section is not None and section.body is not None else self._links

    def _branch_of(self, key: str) -> _Branch:
        route = self._routes[key]
        if route.branch is None:
            route.branch = _Branch(self)
            host = route.row.parentWidget().layout()
            host.insertWidget(host.indexOf(route.row) + 1, route.branch)
            route.branch.setVisible(self._compact or route.disclosure is None or route.disclosure.isChecked())
        return route.branch

    def add_widget(self, widget: QWidget) -> None:
        """Place your own widget in the scrolling list, after what has been added so far.

        It is hidden while the sidebar is compact, unless it has a ``set_compact(bool)`` method: then it stays and
        that method is called with the sidebar's state, now and on every change.
        """
        wrapper = Column(widget)
        self._target().add(wrapper)
        self._add_slot(widget, wrapper)

    def add_footer(self, widget: QWidget) -> None:
        """Place your own widget below the pinned routes.

        It is hidden while the sidebar is compact, unless it has a ``set_compact(bool)`` method, as ``UserCard`` does:
        then it stays and that method is called with the sidebar's state, now and on every change.
        """
        wrapper = Column(widget)
        self._sidebar.add(wrapper)
        self._add_slot(widget, wrapper)

    def _add_slot(self, widget: QWidget, wrapper: QWidget) -> None:
        if callable(getattr(widget, "set_compact", None)):
            self._adaptive.append(widget)
            widget.set_compact(self._compact)
        else:
            self._labels.append(wrapper)
            wrapper.setVisible(not self._compact)

    def set_header(self, widget: QWidget | None) -> None:
        """Show ``widget`` in place of the toggle and title while the sidebar is expanded. ``None`` removes it."""
        old = self._custom_header
        # The same widget again, or a container the caller has already moved the old header into: nothing to delete.
        if old is not None and old is not widget and not (widget is not None and widget.isAncestorOf(old)):
            old.hide()
            old.setParent(None)
            old.deleteLater()
        self._custom_header = widget
        if widget is not None:
            self._sidebar.box().insertWidget(0, widget)
        self._sync_header()

    def _sync_header(self) -> None:
        custom = self._custom_header
        if custom is not None:
            custom.setVisible(not self._compact)
        self._header.setVisible(custom is None or self._compact)

    def set_sidebar_width(self, pixels: int | None) -> None:
        """Set the expanded width. ``None`` goes back to the theme's width."""
        if pixels is not None and (type(pixels) is not int or pixels < 1):
            raise ValueError(f"the sidebar width must be a whole number of pixels or None; got {pixels!r}")
        self._width = pixels
        self._resize_sidebar()

    # ---- trailing content and status ----------------------------------------------------------------------------
    def set_trailing(self, key: str, content: str | QWidget | None, *, reserve: str = "", label: str = "") -> None:
        """Put a count or a widget such as a Badge at the end of a row. ``reserve`` is the widest value expected,
        so the row does not move when the value changes. ``label`` is what a screen reader hears."""
        self._routes[key].button.set_trailing(content, reserve, label)

    def set_status(self, key: str, label: str | None, *, tone: str = "danger") -> None:
        """Show a status dot on a row. A dot has no text, so ``label`` says what it means. ``None`` removes it."""
        button = self._routes[key].button
        if label is None:
            button.set_status("", "")
            return
        if not label.strip():
            raise ValueError("a status dot needs a label: it cannot be shown by colour alone")
        button.set_status(label, check_choice("tone", tone, _STATUS_TONES))

    # ---- folding ------------------------------------------------------------------------------------------------
    def is_section_expanded(self, title: str) -> bool:
        section = self._sections[title]
        return section.body is None or section.header.isChecked()

    def set_section_expanded(self, title: str, expanded: bool) -> None:
        section = self._sections[title]
        if section.body is None:
            raise ValueError(f"section {title!r} is not collapsible")
        section.header.setChecked(expanded)
        self._show_folded(section.body, expanded or self._compact, section.header)

    def is_expanded(self, key: str) -> bool:
        chevron = self._routes[key].disclosure
        return chevron is None or chevron.isChecked()

    def set_expanded(self, key: str, expanded: bool) -> None:
        route = self._routes[key]
        if route.disclosure is None:
            raise ValueError(f"route {key!r} was not added with disclosure=True")
        route.disclosure.setChecked(expanded)
        self._name_disclosure(key)
        if route.branch is not None:
            self._show_folded(route.branch, expanded or self._compact, route.disclosure)

    def _name_disclosure(self, key: str) -> None:
        route = self._routes[key]
        label = route.button.text()
        name = self.tr("Collapse {}") if route.disclosure.isChecked() else self.tr("Expand {}")
        route.disclosure.setAccessibleName(name.format(label))
        route.disclosure.setToolTip(name.format(label))

    @staticmethod
    def _show_folded(content: QWidget, visible: bool, control: QWidget) -> None:
        focused = QApplication.focusWidget()
        had_focus = focused is not None and (focused is content or content.isAncestorOf(focused))
        content.setVisible(visible)
        if had_focus and not visible:
            control.setFocus(Qt.FocusReason.OtherFocusReason)

    def branch_lines(self) -> bool:
        return self._branch_lines

    def set_branch_lines(self, shown: bool) -> None:
        """Draw lines joining nested routes to their parent."""
        self._branch_lines = bool(shown)
        self._sync_branches()

    def _sync_branches(self) -> None:
        for route in self._routes.values():
            if route.branch is not None:
                route.branch.sync()

    def _sync_pairs(self) -> None:
        direction = QBoxLayout.Direction.TopToBottom if self._compact else QBoxLayout.Direction.LeftToRight
        gap = self._tokens.metric("route_gap")
        for pair in self._pairs:
            pair.layout().setDirection(direction)
            pair.layout().setSpacing(gap)

    def _reveal(self, key: str) -> None:
        route = self._routes[key]
        if route.section is not None and not self.is_section_expanded(route.section):
            self.set_section_expanded(route.section, True)
        parent = route.parent
        while parent is not None:
            if not self.is_expanded(parent):
                self.set_expanded(parent, True)
            parent = self._routes[parent].parent

    # ---- routes -------------------------------------------------------------------------------------------------
    def current_route(self) -> str | None:
        index = self.stack.currentIndex()
        return self._keys[index] if index >= 0 else None

    def navigate(self, key: str) -> None:
        if key not in self._keys:
            raise KeyError(key)
        self._reveal(key)
        self.stack.setCurrentIndex(self._keys.index(key))

    def page_transition(self) -> bool:
        return self._page_transition

    def set_page_transition(self, enabled: bool) -> None:
        self._page_transition = bool(enabled)
        if not self._page_transition:
            self._page_anim.stop()
            self._on_page_fade_done()

    def _on_page_fade(self, value: object) -> None:
        if self._fade_widget is not None and shiboken6.isValid(self._fade_widget):
            eff = self._fade_widget.graphicsEffect()
            if isinstance(eff, QGraphicsOpacityEffect):
                eff.setOpacity(float(value))

    def _on_page_fade_done(self) -> None:
        if self._fade_widget is not None and shiboken6.isValid(self._fade_widget):
            self._fade_widget.setGraphicsEffect(None)
        self._fade_widget = None

    def _changed(self, index: int) -> None:
        if self._auto_compact_width is not None:
            self.updateGeometry()
        if index >= 0:
            self._group.button(index).setChecked(True)
            page = self.stack.widget(index)
            theme = current_theme()
            duration = self._tokens.metric("motion")
            if (self._page_transition and duration > 0 and not theme.reduced_motion
                    and self.isVisible() and page is not None):
                self._page_anim.stop()
                self._on_page_fade_done()
                eff = QGraphicsOpacityEffect(page)
                eff.setOpacity(0.0)
                page.setGraphicsEffect(eff)
                self._fade_widget = page
                self._page_anim.setEasingCurve(getattr(QEasingCurve.Type, theme.easing))
                self._page_anim.setDuration(duration)
                self._page_anim.setStartValue(0.0)
                self._page_anim.setEndValue(1.0)
                self._page_anim.start()
            self.route_changed.emit(self._keys[index])

    def is_compact(self) -> bool:
        return self._compact

    def set_compact(self, compact: bool) -> None:
        """Choose a compact or expanded sidebar explicitly, overriding width-based behavior."""
        if self._auto_compact_width is not None:
            self._compact_preference = compact
        self._set_compact(compact)
        self.updateGeometry()

    def reset_compact_preference(self) -> None:
        """Return to width-based compact mode when auto_compact_width was provided."""
        if self._compact_preference is not None:
            self._compact_preference = None
            self._sync_auto_compact(self.width())
            self.updateGeometry()

    def _sync_auto_compact(self, width: int) -> None:
        if self._auto_compact_width is not None and self._compact_preference is None:
            self._set_compact(width < self._auto_compact_width)

    def _route_buttons_in_order(self) -> list[_RouteButton]:
        main = [self._routes[key].button for key in self._keys if not self._routes[key].footer]
        footer = [self._routes[key].button for key in self._keys if self._routes[key].footer]
        return [b for b in main + footer if b.isEnabled() and b.isVisibleTo(self._sidebar)]

    def _move_focus(self, current: _RouteButton, key: int) -> None:
        order = self._route_buttons_in_order()
        if not order:
            return
        index = order.index(current) if current in order else 0
        if key == Qt.Key.Key_Home:
            index = 0
        elif key == Qt.Key.Key_End:
            index = len(order) - 1
        else:
            index = (index + (1 if key == Qt.Key.Key_Down else -1)) % len(order)
        order[index].setFocus(Qt.FocusReason.TabFocusReason)

    def _move_sideways(self, current: _RouteButton, key: int) -> None:
        holder = current.parentWidget()
        if holder not in self._pairs:
            return
        buttons = [w for w in holder.findChildren(_RouteButton) if w.isEnabled() and w.isVisibleTo(self._sidebar)]
        if len(buttons) < 2 or current not in buttons:
            return
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        forward = (key == Qt.Key.Key_Left) if rtl else (key == Qt.Key.Key_Right)
        target_index = buttons.index(current) + (1 if forward else -1)
        if 0 <= target_index < len(buttons):
            buttons[target_index].setFocus(Qt.FocusReason.TabFocusReason)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if (event.type() == QEvent.Type.KeyPress and isinstance(event, QKeyEvent)
                and isinstance(watched, _RouteButton)):
            code = event.key()
            if code in (Qt.Key.Key_Up, Qt.Key.Key_Down, Qt.Key.Key_Home, Qt.Key.Key_End):
                self._move_focus(watched, code)
                return True
            if code in (Qt.Key.Key_Left, Qt.Key.Key_Right):
                self._move_sideways(watched, code)
                return True  # QButtonGroup would otherwise activate the adjacent route
            if code in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and not event.isAutoRepeat():
                watched.click()
                return True
        return super().eventFilter(watched, event)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._sync_auto_compact(event.size().width())

    def minimumSizeHint(self) -> QSize:
        size = super().minimumSizeHint()
        if self._auto_compact_width is not None:
            sidebar_width = self._sidebar.minimumWidth()
            if self._compact_preference is None:
                sidebar_width = min(sidebar_width, self._tokens.metric("compact_width"))
            page = self.stack.currentWidget()
            page_width = max(page.minimumWidth(), page.minimumSizeHint().width()) if page is not None else 0
            size.setWidth(sidebar_width + self._body.box().spacing() + page_width)
        return size

    def _set_compact(self, compact: bool) -> None:
        if compact == self._compact:
            return
        focused = QApplication.focusWidget()
        if focused is not None and not self.isAncestorOf(focused):
            focused = None
        self._compact = compact
        self._adaptive = [w for w in self._adaptive if shiboken6.isValid(w) and self.isAncestorOf(w)]
        for widget in self._adaptive:
            widget.set_compact(compact)
        with QSignalBlocker(self.toggle):
            self.toggle.defaultAction().setChecked(compact)
        label = self.tr("Expand navigation") if compact else self.tr("Collapse navigation")
        self.toggle.setAccessibleName(label)
        self.toggle.defaultAction().setToolTip(label)
        for item in self._labels:
            item.setVisible(not compact)
        for route in self._routes.values():
            route.button.setToolButtonStyle(self._button_style())
            route.button.place_trailing()
            if route.disclosure is not None:
                route.disclosure.setVisible(not compact)
                if route.branch is not None:
                    route.branch.setVisible(compact or route.disclosure.isChecked())
        for section in self._sections.values():
            if section.body is not None:
                section.body.setVisible(compact or section.header.isChecked())
        self._sync_header()
        self._sync_pairs()
        self._sync_branches()
        self._resize_sidebar(animate=True)
        if focused is not None and shiboken6.isValid(focused) and not focused.isVisibleTo(self):
            self.toggle.setFocus(Qt.FocusReason.OtherFocusReason)
        self.compact_changed.emit(compact)

    def _button_style(self) -> Qt.ToolButtonStyle:
        if self._compact:
            return Qt.ToolButtonStyle.ToolButtonIconOnly
        return Qt.ToolButtonStyle.ToolButtonTextBesideIcon

    def _apply_theme(self, theme: ThemeSnapshot) -> None:
        self._tokens = control_tokens(self, "navigation_view", theme)
        self._body.box().setSpacing(self._tokens.metric("layout_gap"))
        self._sidebar.box().setSpacing(self._tokens.metric("sidebar_gap"))
        self._header.box().setSpacing(self._tokens.metric("header_gap"))
        self._links.box().setSpacing(self._tokens.metric("route_gap"))
        for section in self._sections.values():
            if section.body is not None:
                section.body.box().setSpacing(self._tokens.metric("route_gap"))
        self._sync_pairs()
        self._sync_branches()
        self._resize_sidebar(animate=True)
        for button in self._group.buttons():
            self._size_button(button)

    def _resize_sidebar(self, *, animate: bool = False) -> None:
        if self._compact:
            width = self._tokens.metric("compact_width")
        else:
            width = self._width or self._tokens.metric("sidebar_width")
        theme = current_theme()
        duration = self._tokens.metric("motion")
        if animate and duration > 0 and not theme.reduced_motion and self.isVisible():
            self._sidebar_anim.stop()
            self._sidebar_anim.setEasingCurve(getattr(QEasingCurve.Type, theme.easing))
            self._sidebar_anim.setDuration(duration)
            self._sidebar_anim.setStartValue(self._sidebar.width())
            self._sidebar_anim.setEndValue(width)
            self._sidebar_anim.start()
        else:
            self._sidebar_anim.stop()
            self._sidebar.setFixedWidth(width)

    def _size_button(self, button: _RouteButton) -> None:
        button.setMinimumHeight(self._tokens.metric("route_height"))
        size = self._tokens.metric("route_icon_size")
        button.setIconSize(QSize(size, size))
        button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        button.place_trailing()
