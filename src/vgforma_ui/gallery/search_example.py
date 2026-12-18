"""Catalog search screen, rebuilt from library parts.

A working example on sample data: home, searching, results and no matches. It imports only the public ``vgforma_ui``
API, which a test enforces. What had to be hand-built here (the thumbnails and the reflowing grid) is a gap in the
library and is listed in docs/ISSUES.md.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import PurePath

from PySide6.QtCore import QCoreApplication, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPaintEvent, QPen, QResizeEvent
from PySide6.QtWidgets import QGridLayout, QLayout, QStackedWidget, QVBoxLayout, QWidget

from vgforma_ui import (
    Badge,
    Button,
    Card,
    Column,
    ComboBox,
    DropZone,
    EmptyState,
    FlowLayout,
    HeroSurface,
    IconButton,
    Menu,
    ProgressRing,
    Row,
    ScrollArea,
    SearchBox,
    SegmentedControl,
    Slider,
    Spacer,
    StatusBar,
    Text,
    current_theme,
    on_theme_changed,
)


def tr(text: str) -> str:
    return QCoreApplication.translate("SearchExample", text)


@dataclass(frozen=True)
class _Design:
    code: str
    folder: str
    score: int
    kind: str  # "photo" or "cad"


_DESIGNS = (
    _Design("1M94A", "Rings / Bridal", 97, "photo"), _Design("1M95C", "Rings / Bridal", 93, "photo"),
    _Design("2K11B", "Rings / Solitaire", 89, "photo"), _Design("2K14A", "Rings / Solitaire", 86, "cad"),
    _Design("3T07D", "Bangles", 81, "photo"), _Design("3T09A", "Bangles", 78, "photo"),
    _Design("4P52B", "Pendants", 74, "cad"), _Design("4P58C", "Pendants", 71, "photo"),
    _Design("5E30A", "Earrings / Jhumki", 67, "photo"), _Design("5E33B", "Earrings / Jhumki", 58, "photo"),
    _Design("6N02C", "Necklaces", 51, "cad"), _Design("6N08A", "Necklaces", 44, "photo"),
)


def _band(score: int) -> str:
    return "strong" if score >= 85 else "likely" if score >= 65 else "weak"


_BANDS = {"all": ("All", "neutral"), "strong": ("Strong", "success"), "likely": ("Likely", "accent"),
          "weak": ("Weak", "warning")}
_TYPES = ("all", "photo", "cad")


class _Thumb(QWidget):
    """A drawn stand-in for a design photo."""

    def __init__(self, seed: int, side: int | None = None) -> None:
        super().__init__()
        self._seed = seed
        if side is None:
            self.setFixedHeight(128)
        else:
            self.setFixedSize(side, side)
        on_theme_changed(self, lambda _theme: self.update())

    def paintEvent(self, event: QPaintEvent) -> None:
        theme = current_theme()
        box = QRectF(self.rect())
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(theme.color("canvas")))
            painter.drawRoundedRect(box, theme.radius("md"), theme.radius("md"))
            r = min(box.width(), box.height()) * 0.28
            c = box.center()
            stone = QPainterPath(c + QPointF(0, r))
            for point in ((-r, -r * 0.25), (-r * 0.55, -r), (r * 0.55, -r), (r, -r * 0.25)):
                stone.lineTo(c + QPointF(*point))
            stone.closeSubpath()
            painter.setBrush(QColor.fromHsv((self._seed * 47) % 360, 110, 165 if theme.is_dark else 205))
            painter.setPen(QPen(QColor(theme.color("border")), 1.2))
            painter.drawPath(stone)


class _Grid(QWidget):
    """Lays its tiles out in as many columns as fit."""

    def __init__(self, tiles: Sequence[QWidget], min_tile: int = 176) -> None:
        super().__init__()
        self._tiles = list(tiles)
        self._shown = list(tiles)
        self._min_tile = min_tile
        self._columns = 0
        self._layout = QGridLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        self._layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.setMinimumWidth(min_tile)
        for tile in self._tiles:
            tile.setParent(self)

    def show_tiles(self, shown: Sequence[QWidget]) -> None:
        self._shown = list(shown)
        self._place(force=True)

    def _place(self, *, force: bool = False) -> None:
        gap = self._layout.horizontalSpacing()
        columns = max(1, (self.width() + gap) // (self._min_tile + gap))
        if columns == self._columns and not force:
            return
        while self._layout.count():
            self._layout.takeAt(0)
        for column in range(max(columns, self._columns)):
            self._layout.setColumnStretch(column, 1 if column < columns else 0)
        self._columns = columns
        for tile in self._tiles:
            tile.setVisible(tile in self._shown)
        for index, tile in enumerate(self._shown):
            self._layout.addWidget(tile, index // columns, index % columns)
        self._layout.activate()
        rows = -(-len(self._shown) // columns)
        height = max((t.sizeHint().height() for t in self._shown), default=0)
        self.setMinimumHeight(rows * height + max(0, rows - 1) * self._layout.verticalSpacing())

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._place()


class SearchExample(QWidget):
    """The whole screen. ``delay_ms`` is how long the pretend search takes."""

    def __init__(self, parent: QWidget | None = None, *, delay_ms: int = 1200) -> None:
        super().__init__(parent)
        self.state = "home"
        self.shown: list[_Design] = []
        self._query = ""
        self._photo = False
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(delay_ms)
        self._timer.timeout.connect(self.finish)

        # Not shown: it supplies the file dialog, the type filter and drops anywhere on this screen.
        self.photos = DropZone(tr("Choose a photo to search"), self, extensions=(".png", ".jpg", ".jpeg"),
                               max_items=1, icon="image")
        self.photos.hide()
        self.photos.paths_selected.connect(lambda paths: self.search_photo(PurePath(paths[0]).name))
        self.photos.paths_rejected.connect(lambda _paths: self.status.setText(self.photos.message()))
        self.photos.add_drop_target(self)

        self.pages = QStackedWidget()
        self._views = {"home": self._home(), "searching": self._searching(), "results": self._results()}
        for view in self._views.values():
            self.pages.addWidget(view)

        bar = StatusBar()
        bar.setSizeGripEnabled(False)
        bar.add_item(tr("615 designs indexed"), icon="success", tone="success")
        self.status = bar.add_item(tr("Ready"), side="end")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.pages, 1)
        layout.addWidget(bar)
        self._show("home")

    # ---- views --------------------------------------------------------------------------------------------------
    def _home(self) -> QWidget:
        self.box = SearchBox(tr("Search designs"), placeholder=tr("Describe it or type a design code"), size="lg",
                             action=tr("Search"))
        modes = Menu(parent=self.box)
        for mode in (tr("Smart"), tr("Code or name"), tr("Text on the image"), tr("AI description")):
            action = modes.add_item(mode)
            action.triggered.connect(lambda _checked=False, text=mode: self.box.set_chip(text, modes))
        self.box.set_chip(tr("Smart"), modes)
        camera = self.box.add_icon_action("camera", tr("Search by photo"))
        camera.clicked.connect(self.photos.open_dialog)
        self.box.search_requested.connect(self.search_text)
        self.hero = HeroSurface(self.box, title=tr("Search your designs"), accent=tr("designs"))
        return Column(self.hero, padding=3)

    def _searching(self) -> QWidget:
        ring = ProgressRing(label=tr("Searching"), size="lg")
        ring.setRange(0, 0)
        self.searching_for = Text(variant="muted", wrap=False)
        cancel = Button(tr("Cancel"), variant="secondary")
        cancel.clicked.connect(self.cancel)
        self.cancel_button = cancel
        return Column(
            Spacer(),
            Row(Spacer(), ring, Spacer()),
            Row(Spacer(), Text(tr("Searching 615 designs"), variant="heading", wrap=False), Spacer()),
            Row(Spacer(), self.searching_for, Spacer()),
            Row(Spacer(), cancel, Spacer()),
            Spacer(), gap=3, padding=4,
        )

    def _results(self) -> QWidget:
        self.query_title = Text(variant="heading")
        self.query_info = Text(variant="muted")
        self.refine = SearchBox(tr("Refine with words"), placeholder=tr("Refine with words, e.g. round diamonds"))
        self.balance = ComboBox(tr("How much the words count"),
                                [tr("Mostly photo"), tr("Balanced"), tr("Mostly words")])
        self.balance.setCurrentIndex(1)
        self.refine_row = Row(self.refine, self.balance, gap=2, align="center")
        self.refine_row.box().setStretch(0, 1)

        self.back = Button(tr("New search"), variant="secondary")
        self.back.clicked.connect(self.clear)
        rerun = Button(tr("Re-run"), variant="secondary")
        rerun.clicked.connect(self._start)
        self.crop = Button(tr("Crop"), variant="secondary")
        self.crop.clicked.connect(lambda: self.status.setText(tr("Cropping is not part of this example")))
        self.new_photo = Button(tr("New photo"))
        self.new_photo.clicked.connect(self.photos.open_dialog)

        self.thumb = _Thumb(3, side=72)
        words = Column(self.query_title, self.query_info, gap=1)
        top = Row(self.thumb, words, gap=3, align="center")
        top.box().setStretch(1, 1)
        query = Card(top, self.refine_row, Row(self.back, rerun, self.crop, Spacer(), self.new_photo, gap=2),
                     padding=3)

        self.bands = SegmentedControl(tr("Match strength"), size="sm")
        for key, (label, _tone) in _BANDS.items():
            self.bands.add_item(key, tr(label))
        self.bands.selection_changed.connect(lambda _key: self._filter())
        self.kind = ComboBox(tr("File type"), [tr("Photos + 3D files"), tr("Photos only"), tr("3D files only")])
        self.kind.currentIndexChanged.connect(lambda _index: self._filter())
        self.minimum = Slider(tr("Minimum match"), maximum=95, suffix="%")
        self.minimum.setFixedWidth(120)
        self.minimum_label = Text(variant="caption", wrap=False)
        self.minimum_label.setMinimumWidth(56)
        self.minimum.valueChanged.connect(lambda _value: self._filter())
        more = IconButton("more", tr("More options"))
        menu = Menu(parent=more)
        export = menu.add_item(tr("Export results"))
        export.triggered.connect(lambda: self.status.setText(tr("Exporting is not part of this example")))
        more.clicked.connect(lambda: menu.popup(more.mapToGlobal(more.rect().bottomLeft())))

        self._tiles: dict[str, QWidget] = {}
        for index, design in enumerate(_DESIGNS):
            label, tone = _BANDS[_band(design.score)]
            badges = [Badge(f"{tr(label)} {design.score}%", tone=tone)]
            if design.kind == "cad":
                badges.append(Badge(tr("3D")))
            self._tiles[design.code] = Card(
                _Thumb(index), Text(design.code, wrap=False), Text(design.folder, variant="caption", wrap=False),
                Row(*badges, Spacer(), gap=1), padding=2,
            )
        self.grid = _Grid(list(self._tiles.values()))
        grid_area = ScrollArea(self.grid, stable_gutter=True)
        self.empty = EmptyState(tr("No matching designs"), icon="search")
        self.empty.action_triggered.connect(self._empty_action)
        self.body = QStackedWidget()
        self.body.addWidget(grid_area)
        self.body.addWidget(self.empty)

        filters = QWidget()
        filter_layout = FlowLayout(filters)
        filter_layout.addWidget(self.kind)
        filter_layout.addWidget(Row(self.minimum_label, self.minimum, gap=2, align="center"))
        view = Column(
            query,
            Row(self.bands, Spacer(), more, gap=2, align="center"),
            filters,
            self.body, gap=3, padding=3,
        )
        view.box().setStretch(3, 1)
        return view

    # ---- flow ---------------------------------------------------------------------------------------------------
    def search_text(self, query: str) -> None:
        self._query, self._photo = query, False
        self._start()

    def search_photo(self, name: str) -> None:
        self._query, self._photo = name, True
        self._start()

    def _start(self) -> None:
        self.searching_for.setText(self._query)
        self.status.setText(tr("Searching"))
        self._show("searching")
        self._timer.start()

    def finish(self) -> None:
        """Show the results of the pretend search now."""
        self._timer.stop()
        self.query_title.setText(self._query)
        self.refine_row.setVisible(self._photo)
        self.crop.setVisible(self._photo)
        self.thumb.setVisible(self._photo)
        for control in (self.bands, self.kind, self.minimum):
            control.blockSignals(True)
        self.bands.set_current_key("all")
        self.kind.setCurrentIndex(0)
        self.minimum.setValue(0)
        for control in (self.bands, self.kind, self.minimum):
            control.blockSignals(False)
        self._filter()
        self._show("results")

    def cancel(self) -> None:
        self._timer.stop()
        self.clear()

    def clear(self) -> None:
        self._timer.stop()
        self.box.clear()
        self.refine.clear()
        self.status.setText(tr("Ready"))
        self._show("home")
        self.box.setFocus()

    def _found(self) -> Sequence[_Design]:
        return () if self._query.strip().lower() == "nothing" else _DESIGNS

    def _filter(self) -> None:
        kind, minimum = _TYPES[self.kind.currentIndex()], self.minimum.value()
        eligible = [d for d in self._found() if kind in ("all", d.kind) and d.score >= minimum]
        for key, (label, _tone) in _BANDS.items():
            count = len(eligible) if key == "all" else sum(_band(d.score) == key for d in eligible)
            self.bands.set_item_text(key, f"{tr(label)} {count}")
        band = self.bands.current_key()
        self.shown = [d for d in eligible if band in ("all", _band(d.score))]
        self.grid.show_tiles([self._tiles[d.code] for d in self.shown])
        self.minimum_label.setText(tr("Min {}%").format(minimum))
        total = len(self._found())
        self.query_info.setText(tr("{} of {} designs shown").format(len(self.shown), total))
        self.status.setText(tr("{} results").format(len(self.shown)))
        if not total:
            self.empty.set_message(tr("Try fewer words, a design code, or search with a photo."))
            self.empty.set_action(tr("New search"))
        elif not self.shown:
            self.empty.set_message(tr("Some designs matched, but the filters above are hiding them."))
            self.empty.set_action(tr("Show all matches"))
        self.body.setCurrentIndex(0 if self.shown else 1)

    def _empty_action(self) -> None:
        if self._found():
            self.finish()
        else:
            self.clear()

    def _show(self, state: str) -> None:
        self.state = state
        self.pages.setCurrentWidget(self._views[state])


def search_example_page() -> QWidget:
    return SearchExample()
