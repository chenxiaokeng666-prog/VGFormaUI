"""A full settings screen built only from library components, with made-up settings for a made-up photo app.

It is the proof that the settings components compose into a real screen: no custom painting, no style sheets and no
widget subclasses here. If this file needs one of those, the library is missing something.
"""
from __future__ import annotations

from PySide6.QtCore import QCoreApplication, Qt
from PySide6.QtWidgets import QScrollArea, QStackedWidget, QWidget

from vgforma_ui import (
    Button,
    Column,
    ComboBox,
    Row,
    SegmentedControl,
    SettingsExpander,
    SettingsRow,
    SettingsSection,
    Spacer,
    Switch,
    Text,
    Tooltip,
)
from vgforma_ui.components._base import mark_scrollbars


def tr(message: str) -> str:
    return QCoreApplication.translate("VGFormaGallery", message)


def _row(icon: str, title: str, description: str, control: QWidget) -> SettingsRow:
    return SettingsRow(tr(title), control, description=tr(description) if description else "",
                       icon=icon, icon_style="tile")


def _choice(label: str, *items: str) -> ComboBox:
    return ComboBox(tr(label), [tr(item) for item in items])


def _switch(label: str, checked: bool = True) -> Switch:
    return Switch(tr(label), checked=checked, state_text=True)


def _tab(*sections: QWidget) -> QScrollArea:
    body = Column(*sections, Spacer(), gap=6, padding=1)
    area = QScrollArea()
    area.setProperty("vgf", "gallery-scroll")
    mark_scrollbars(area)
    area.setWidgetResizable(True)
    area.setFrameShape(QScrollArea.Shape.NoFrame)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    area.setWidget(body)
    area.viewport().setAutoFillBackground(False)
    body.setAutoFillBackground(False)
    return area


def _general() -> QWidget:
    measure = Button(tr("Measure again"), icon="refresh", variant="outline")
    Tooltip(measure, tr("Times each model on every processor again."))
    return _tab(
        SettingsSection(
            _row("palette", "Theme", "Dark, light, or match Windows.",
                 _choice("Theme", "Light", "Dark", "Match Windows")),
            title=tr("Appearance"),
        ),
        SettingsSection(
            _row("monitor", "AI processor",
                 "Atlas measures each AI model on the CPU and on every graphics card the first time it starts, "
                 "and uses whichever is faster.",
                 Row(_choice("AI processor", "Automatic (recommended)", "CPU", "Graphics card"), measure,
                     gap=2, align="center")),
            _row("database", "AI model size",
                 "Automatic: full precision here (this PC has 32 GB of memory); compact is used below 12 GB. "
                 "Takes effect after restarting Atlas.",
                 _choice("AI model size", "Automatic (recommended)", "Full precision", "Compact")),
            title=tr("AI on this PC"),
        ),
        SettingsSection(
            _row("folder", "App data folder", r"C:\Users\Sample\AppData\Local\Atlas",
                 Button(tr("Open"), icon="folder-open", variant="outline")),
            _row("history", "Activity log",
                 "When folders were added, indexing ran, settings changed, backups were made and files were removed.",
                 Button(tr("View"), icon="history", variant="outline")),
            title=tr("Data"),
        ),
        SettingsSection(
            _row("info", "Atlas", "Version 1.5.0", Button(tr("About"), icon="info", variant="outline")),
            title=tr("About"),
        ),
    )


def _search() -> QWidget:
    return _tab(
        SettingsSection(
            _row("grid", "Results per search", "How many matches to show for each search.",
                 _choice("Results per search", "60", "120", "240")),
            _row("filter", "Default minimum match", "Hide visual matches below this score.",
                 _choice("Default minimum match", "0%", "25%", "50%")),
            title=tr("Results"),
        ),
        SettingsSection(
            _row("image", "Photo search method", "Two-stage AI finds the right design more often.",
                 _choice("Photo search method", "Two-stage AI (recommended)", "Fast")),
            title=tr("Photo search"),
        ),
        SettingsSection(
            _row("eye", "Sharper 3D pictures",
                 "Save a larger (900 px) picture of each 3D file for viewing. Uses more disk space.",
                 _switch("Sharper 3D pictures", checked=False)),
            title=tr("3D files"),
        ),
    )


_PRESETS = (
    ("Balanced (recommended)",
     "New images get photo and AI search while they are indexed. Text printed on them is read at the same time when "
     "up to 200 files are added; bigger batches are read in the background."),
    ("Everything at once", "New images get photo search, AI search and printed text in one pass. Slower to finish."),
    ("Skip text on images", "New images get photo and AI search. Text printed on them is not read."),
)


def _indexing() -> QWidget:
    restart = Button(tr("Restart"), icon="refresh", variant="outline")
    background = _switch("Index in the background")
    watch = _switch("Watch folders for changes")
    preset = _choice("Indexing preset", *(name for name, _ in _PRESETS))
    preset_row = _row("sliders", "Indexing preset", _PRESETS[0][1], preset)
    speed = _choice("Background indexing speed", "Automatic", "Gentle", "Fast")
    cool = _switch("Keep my PC cool")
    engine = _choice("Text-reading engine", "Accurate", "Fast")

    def background_changed(on: bool) -> None:
        for control in (restart, watch, speed, cool):
            control.setEnabled(on)

    def preset_changed(index: int) -> None:
        preset_row.set_description(tr(_PRESETS[index][1]))
        engine.setEnabled(_PRESETS[index][0] != "Skip text on images")

    background.toggled.connect(background_changed)
    preset.currentIndexChanged.connect(preset_changed)

    advanced = SettingsExpander(tr("Advanced"), SettingsSection(
        _row("clock", "Background indexing speed", "Automatic adapts to what the PC is doing.", speed),
        _row("pause", "Keep my PC cool", "Long indexing jobs take short rests so the CPU doesn't run hot.", cool),
        _row("text", "Text-reading engine (OCR)", "Used to read the text printed on images.", engine),
        card=False,
    ))
    return _tab(
        SettingsSection(_row("server", "Background indexer", "", restart), title=tr("Status")),
        SettingsSection(
            _row("power", "Index in the background", "Keeps the library up to date, even when Atlas is closed.",
                 background),
            _row("clock", "Automatic sync", "Pick up new, changed and deleted images.",
                 _choice("Automatic sync", "Every 15 minutes", "Every hour", "Off")),
            _row("play", "Sync when Atlas starts", "Quickly checks folders for changes on launch.",
                 _switch("Sync when Atlas starts")),
            _row("eye", "Watch folders for changes", "Index new or edited images about 20 seconds after they appear.",
                 watch),
            title=tr("Keeping the library up to date"),
        ),
        Column(SettingsSection(preset_row, title=tr("What new images get")), advanced, gap=3),
    )


def _later(title: str) -> QWidget:
    return _tab(Text(tr("{} is not part of this example.").format(tr(title)), variant="muted"))


def settings_example_page() -> QWidget:
    tabs = SegmentedControl(tr("Settings sections"), equal_widths=True)
    stack = QStackedWidget()
    builders = (
        ("General", _general), ("Search", _search), ("Indexing", _indexing),
        ("AI models", None), ("Backup", None), ("Licence", None),
    )
    for name, build in builders:
        stack.addWidget(build() if build else _later(name))
        tabs.add_item(name.lower(), tr(name))
    tabs.currentChanged.connect(stack.setCurrentIndex)
    page = Column(Text(tr("Settings"), variant="display"), Row(tabs, Spacer()), gap=4, padding=6)
    page.add(stack, 1)
    return page
