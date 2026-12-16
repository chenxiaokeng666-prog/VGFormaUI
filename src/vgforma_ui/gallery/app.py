"""Component gallery: every shipped component in its states, with theme and mode switches.

Run:  python -m vgforma_ui.gallery   (or the ``vgforma-gallery`` command)

The core library never imports this module.
"""
from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication, QButtonGroup, QComboBox, QMainWindow, QScrollArea, QStackedWidget, QWidget

from vgforma_ui import (
    PRESETS,
    Button,
    Card,
    Column,
    FormField,
    Page,
    Row,
    Separator,
    Spacer,
    Text,
    TextInput,
    ThemeManager,
    VirtualList,
)
from vgforma_ui.data.provider import ListItem


class _SyntheticDesigns:
    """100,000 made-up rows, generated on demand (nothing is held in memory up front)."""

    def __init__(self, count: int = 100_000) -> None:
        self._count = count

    def total(self) -> int:
        return self._count

    def fetch(self, offset: int, limit: int) -> list[ListItem]:
        end = min(offset + limit, self._count)
        return [ListItem(i, f"Design D-{i:06d}", f"Category {i % 12 + 1} · {(i * 37) % 900 + 100} KB")
                for i in range(offset, end)]


def _scroll(widget: QWidget) -> QScrollArea:
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setFrameShape(QScrollArea.Shape.NoFrame)
    area.setWidget(widget)
    area.viewport().setAutoFillBackground(False)
    widget.setAutoFillBackground(False)
    return area


def buttons_page() -> QWidget:
    col = Column(Text("Buttons", variant="title"), gap=4)
    for size in ("sm", "md", "lg"):
        row = Row(gap=2, align="center")
        for variant in ("primary", "secondary", "outline", "ghost", "danger"):
            row.add(Button(variant.title(), variant=variant, size=size))
        row.add(Spacer())
        col.add(Column(Text(f"Size {size}", variant="caption"), row, gap=1))
    disabled = Row(*(Button(v.title(), variant=v) for v in ("primary", "secondary", "outline", "ghost", "danger")),
                   Spacer(), gap=2)
    for i in range(disabled.box().count()):
        item = disabled.box().itemAt(i)
        if item.widget():
            item.widget().setEnabled(False)
    col.add(Column(Text("Disabled", variant="caption"), disabled, gap=1))

    save = Button("Save changes", variant="primary")
    status = Text("Press the button: it stays the same size and ignores clicks while busy.", variant="muted")
    stop = Button("Stop", variant="outline")
    save.clicked.connect(lambda: (save.set_loading(True), status.setText("Saving…")))
    stop.clicked.connect(lambda: (save.set_loading(False), status.setText("Stopped.")))
    col.add(Card(Row(save, stop, Spacer(), gap=2), status, header="Busy state"))
    col.add(Spacer())
    return col


def inputs_page() -> QWidget:
    name = TextInput(placeholder="e.g. Spring collection", clearable=True)
    code = TextInput(placeholder="D-000123")
    code_field = FormField("Design code", code, help="Letters, digits and dashes.", required=True)

    def check(text: str) -> None:
        bad = bool(text) and not all(ch.isalnum() or ch == "-" for ch in text)
        code_field.set_error("Use only letters, digits and dashes." if bad else None)

    code.textChanged.connect(check)
    disabled = TextInput("Read-only value")
    disabled.setReadOnly(True)
    off = TextInput("Disabled")
    off.setEnabled(False)
    return Column(
        Text("Inputs", variant="title"),
        Card(FormField("Collection name", name, help="Shown in search results."), code_field,
             FormField("Library path", disabled, help="Read-only."), FormField("Licence key", off),
             header="Form fields"),
        Row(*(TextInput(placeholder=f"Size {s}", size=s) for s in ("sm", "md", "lg")), gap=2, align="center"),
        Spacer(),
        gap=4,
    )


def text_page() -> QWidget:
    return Column(
        Text("Text", variant="display"),
        Text("Title text", variant="title"),
        Text("Heading text", variant="heading"),
        Text("Body text wraps to the available width. " * 4),
        Text("Muted text for secondary information.", variant="muted"),
        Text("Caption text for hints and metadata.", variant="caption"),
        Text("Error text for validation messages.", variant="error"),
        Separator(),
        Text("<b>Plain text by default:</b> tags are shown, not run."),
        Spacer(),
        gap=3,
    )


def list_page() -> QWidget:
    view = VirtualList(_SyntheticDesigns())
    info = Text("100,000 synthetic rows, fetched 200 at a time and painted by a delegate.", variant="muted")
    picked = Text("Press Enter or double-click a row.", variant="caption")
    view.item_activated.connect(lambda item: picked.setText(f"Opened {item.title} (id {item.id})"))
    col = Column(Text("Virtual list", variant="title"), info, gap=3)
    col.add(view, 1)
    col.add(picked)
    return col


class GalleryWindow(QMainWindow):
    def __init__(self, theme: ThemeManager) -> None:
        super().__init__()
        self.setWindowTitle("VGForma UI gallery")
        self._theme = theme
        self.stack = QStackedWidget()
        pages = (("Buttons", buttons_page()), ("Inputs", inputs_page()), ("Text", text_page()),
                 ("Virtual list", list_page()))
        nav = Column(Text("VGForma UI", variant="heading"), Text("Gallery", variant="caption"), gap=1)
        group = QButtonGroup(self)
        for i, (name, page) in enumerate(pages):
            self.stack.addWidget(page if name == "Virtual list" else _scroll(page))
            b = Button(name, variant="ghost")
            b.setCheckable(True)
            b.setChecked(i == 0)
            group.addButton(b, i)
            nav.add(b)
        group.idClicked.connect(self.stack.setCurrentIndex)
        nav.add(Spacer())

        preset = QComboBox()
        preset.setAccessibleName("Theme preset")
        preset.addItems([p.title() for p in PRESETS])
        preset.currentIndexChanged.connect(lambda i: self._theme.set_preset(PRESETS[i]))
        mode = QComboBox()
        mode.setAccessibleName("Colour mode")
        modes = ("system", "light", "dark")
        mode.addItems([m.title() for m in modes])
        mode.currentIndexChanged.connect(lambda i: self._theme.set_mode(modes[i]))
        nav.add(Text("Theme", variant="caption"))
        nav.add(preset)
        nav.add(Text("Mode", variant="caption"))
        nav.add(mode)
        nav.setFixedWidth(200)

        body = Row(nav, gap=6)
        body.add(self.stack, 1)
        self.setCentralWidget(Page(body))
        self.resize(1100, 720)


def main() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    theme = ThemeManager.install(app, preset="minimal", mode="system")
    window = GalleryWindow(theme)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
