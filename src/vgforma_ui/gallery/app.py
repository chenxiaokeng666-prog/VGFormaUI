"""Component gallery: every shipped component in its states, with theme and mode switches.

Run:  python -m vgforma_ui.gallery   (or the ``vgforma-gallery`` command)

The core library never imports this module.
"""
from __future__ import annotations

import sys

from PySide6.QtCore import QSignalBlocker
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QApplication, QGridLayout, QMainWindow, QScrollArea, QWidget

from vgforma_ui import (
    ICONS,
    PRESETS,
    AccentPicker,
    Button,
    Card,
    Column,
    ComboBox,
    FormField,
    Icon,
    IconButton,
    NavigationView,
    Page,
    Row,
    Separator,
    SettingsExpander,
    Slider,
    Spacer,
    Switch,
    Text,
    TextInput,
    ThemeManager,
    VirtualList,
    set_window_mica,
    themed_icon,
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


def sliders_page() -> QWidget:
    zoom = Slider("Thumbnail size", minimum=64, maximum=320, value=144, suffix=" px")
    zoom.setSingleStep(8)
    zoom.setPageStep(32)
    live = Text("144 px")
    live.setWordWrap(False)
    live.ensurePolished()
    live.setMinimumWidth(live.fontMetrics().horizontalAdvance("888 px"))
    committed = Text("Applied size: 144 px", variant="muted")
    zoom.valueChanged.connect(lambda value: live.setText(f"{value} px"))
    zoom.value_committed.connect(lambda value: committed.setText(f"Applied size: {value} px"))
    cutoff = Slider("Match threshold", value=75, suffix="%")
    cutoff.setTickInterval(10)
    cutoff.setTickPosition(Slider.TickPosition.TicksBelow)
    percent = Text("75%")
    percent.setWordWrap(False)
    percent.ensurePolished()
    percent.setMinimumWidth(percent.fontMetrics().horizontalAdvance("100%"))
    cutoff.valueChanged.connect(lambda value: percent.setText(f"{value}%"))
    disabled = Slider("Locked value", value=40)
    disabled.setEnabled(False)
    return Column(
        Text("Sliders", variant="title"),
        Text("Drag or use the arrow keys. Home and End jump to the limits.", variant="muted"),
        Card(Row(zoom, live), committed, header="Thumbnail size"),
        Card(Row(cutoff, percent), header="Match threshold"),
        Card(disabled, header="Locked value"),
        Spacer(), gap=4,
    )


def switches_page(theme: ThemeManager) -> QWidget:
    previews = Switch("Show thumbnail previews", checked=True)
    cache = Switch("Keep previews in memory")
    previews.toggled.connect(cache.setEnabled)
    locked_on = Switch("Local storage", checked=True)
    locked_off = Switch("Cloud sync")
    for switch in (locked_on, locked_off):
        switch.setEnabled(False)
    motion = Switch("Reduce motion", checked=theme.snapshot.reduced_motion)
    motion.toggled.connect(theme.set_reduced_motion)
    return Column(
        Text("Switches", variant="title"),
        Text("Click a label or press Space to change a setting.", variant="muted"),
        Card(previews, cache, header="Previews"),
        Card(locked_on, locked_off, header="Managed preferences"),
        Card(motion, Text("Applies to the entire gallery.", variant="muted"), header="Motion"),
        Spacer(), gap=4,
    )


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


def icons_page() -> QWidget:
    samples = QWidget()
    grid = QGridLayout(samples)
    grid.setContentsMargins(0, 0, 0, 0)
    labels = []
    for i, name in enumerate(ICONS):
        label = Text(name)
        labels.append(label)
        grid.addWidget(Row(Icon(name, accessible_name=name), label, Spacer(), align="center"), *divmod(i, 3))
    status = Text("Use the actions below or press Ctrl+Shift+G.", variant="muted")
    command = QAction(themed_icon("grid"), "Icons only", samples)
    command.setShortcut("Ctrl+Shift+G")
    command.setCheckable(True)
    for label in labels:
        command.toggled.connect(label.setHidden)
    command.toggled.connect(lambda on: status.setText("Icons only" if on else "Icons and names"))
    toggle = IconButton(command, "Icons only")
    add = IconButton("add", "Add preview icon")
    preview = Row(gap=1)

    def append_preview() -> None:
        if preview.box().count() == 5:
            for _ in range(5):
                preview.box().takeAt(0).widget().deleteLater()
        preview.add(Icon("check", role="accent", accessible_name="Added"))

    add.clicked.connect(append_preview)
    disabled = IconButton("save", "Save")
    disabled.defaultAction().setEnabled(False)
    return Column(Text("Icons", variant="title"), Card(samples, header="Vector icons"),
                  Card(status, Row(toggle, add, disabled, preview, Spacer()), header="Actions"), Spacer(), gap=3)


class GalleryWindow(QMainWindow):
    def __init__(self, theme: ThemeManager) -> None:
        super().__init__()
        self.setWindowTitle("VGForma UI gallery")
        self._theme = theme
        nav = self.navigation = NavigationView(title="VGForma UI")
        self.stack = nav.stack
        nav.add_section("Controls")
        for name, icon, page in (
            ("Appearance", "palette", self._appearance()), ("Icons", "grid", icons_page()),
            ("Buttons", "button", buttons_page()), ("Inputs", "input", inputs_page()),
            ("Switches", "switch", switches_page(theme)), ("Sliders", "sliders", sliders_page()),
            ("Text", "text", text_page()),
        ):
            nav.add_page(name.lower(), name, _scroll(page), icon=icon)
        nav.add_section("Data")
        nav.add_page("list", "Virtual list", list_page(), icon="list")

        self._sidebar_preset = ComboBox("Theme preset", [p.title() for p in PRESETS])
        self._sidebar_mode = ComboBox("Colour mode", ["System", "Light", "Dark"])
        for combo in (self._preset, self._sidebar_preset):
            combo.currentIndexChanged.connect(self._select_preset)
        for combo in (self._mode, self._sidebar_mode):
            combo.currentIndexChanged.connect(self._select_mode)
        theme.theme_changed.connect(self._sync_selectors)
        self._sync_selectors()
        nav.add_footer(Column(Text("Theme", variant="caption"), self._sidebar_preset,
                              Text("Mode", variant="caption"), self._sidebar_mode, gap=1))
        self.setCentralWidget(Page(nav))
        self.resize(1100, 720)
        theme.theme_changed.connect(self._update_frame)
        self._update_frame()

    def _select_preset(self, index: int) -> None:
        if index >= 0:
            self._theme.set_preset(PRESETS[index])

    def _select_mode(self, index: int) -> None:
        if index >= 0:
            self._theme.set_mode(("system", "light", "dark")[index])

    def _sync_selectors(self) -> None:
        theme = self._theme
        for combo in (self._preset, self._sidebar_preset):
            with QSignalBlocker(combo):
                combo.setPlaceholderText(theme.theme_id)
                combo.setCurrentIndex(combo.findText(theme.theme_id.title()))
        for combo in (self._mode, self._sidebar_mode):
            with QSignalBlocker(combo):
                combo.setItemText(0, f"System ({theme.snapshot.mode.title()})" if theme.mode_setting == "system"
                                  else "System")
                combo.setCurrentIndex(("system", "light", "dark").index(theme.mode_setting))

    def _update_frame(self) -> None:
        ok = set_window_mica(self, self._mica.isChecked(), dark=self._theme.snapshot.is_dark)
        if not ok:
            self._mica.setEnabled(False)
            self._mica.setChecked(False)
            message = "Solid background on this platform."
        elif self._mica.isChecked():
            message = "Windows controls the title bar effect and its visibility."
        else:
            message = "Solid title bar requested."
        self._frame_status.setText(message)

    def _sync_accent(self) -> None:
        name = self._theme.accent
        self._accent_picker.set_accent(name)
        self._accent_label.setText(name.title() if name else "Using preset colour")
        self._restore_accent.setEnabled(name is not None)

    def _appearance(self) -> QWidget:
        self._preset = ComboBox("Design preset", [p.title() for p in PRESETS])
        self._mode = ComboBox("Appearance mode", ["System", "Light", "Dark"])
        self._mica = Switch("Mica", checked=True)
        self._frame_status = Text("", variant="muted")
        self._mica.clicked.connect(self._update_frame)
        layout = ComboBox("Display layout", ["Duplicate displays", "Extend displays", "Display 1", "Display 2"])
        layout.setCurrentIndex(1)
        locked = ComboBox("Output", ["Automatic"])
        locked.setEnabled(False)
        reset = Button("Reset", variant="secondary")
        reset.clicked.connect(lambda: layout.setCurrentIndex(1))
        preview = Button("Preview", variant="primary")
        result = Text("Preview only. Your display settings stay unchanged.", variant="muted")
        for control in (self._mode, self._preset, layout, locked):
            control.setMinimumContentsLength(15)
            control.setSizeAdjustPolicy(ComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        preview.clicked.connect(lambda: result.setText(f"Preview selected: {layout.currentText()}"))
        backdrop = Row(Column(Text("Window backdrop"), self._frame_status, gap=1), self._mica, align="center")
        actions = Row(result, reset, preview, align="center")
        for row in (backdrop, actions):
            row.box().setStretch(0, 1)
        picker = AccentPicker(accent=self._theme.accent)
        picker.accent_changed.connect(self._theme.set_accent)
        label = Text("", variant="muted")
        restore = Button("Use preset colour", variant="secondary")
        restore.clicked.connect(lambda: self._theme.set_accent(None))

        self._accent_picker = picker
        self._accent_label = label
        self._restore_accent = restore
        self._sync_accent()
        self._theme.theme_changed.connect(self._sync_accent)
        accents = Column(picker, Row(label, Spacer(), restore, align="center"), padding=4, gap=2)
        return Column(
            Text("Appearance", variant="title"),
            SettingsExpander("Choose your mode", Column(
                Row(Text("Design preset"), Spacer(), self._preset, align="center"),
                Separator(), Row(Text("Colour mode"), Spacer(), self._mode, align="center"),
                padding=4, gap=2), expanded=True),
            Card(backdrop),
            SettingsExpander("Accent colour", accents, expanded=True),
            Card(Row(Text("Multiple displays"), Spacer(), layout, align="center"),
                 Separator(), Row(Text("Output"), Spacer(), locked, align="center"),
                 Separator(), actions),
            Spacer(), gap=3,
        )


def main() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    theme = ThemeManager.install(app, preset="mist", mode="system")
    window = GalleryWindow(theme)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
