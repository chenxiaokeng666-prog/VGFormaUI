"""Component gallery: every shipped component in its states, with theme and mode switches.

Run:  python -m vgforma_ui.gallery   (or the ``vgforma-gallery`` command)

The core library never imports this module.
"""
from __future__ import annotations

import sys
import threading
from collections.abc import Callable

from PySide6.QtCore import QCoreApplication, QPointF, QSignalBlocker, Qt, QTimer
from PySide6.QtGui import QAction, QColor, QImage, QPainter, QPolygonF
from PySide6.QtWidgets import QApplication, QGridLayout, QMainWindow, QStackedWidget, QWidget

from vgforma_ui import (
    ICONS,
    PRESETS,
    AccentPicker,
    Badge,
    Button,
    ButtonAppearance,
    CancelToken,
    Card,
    Checkbox,
    Column,
    ComboBox,
    CompareViewer,
    ConfirmDialog,
    ContentDialog,
    DetailedListItem,
    DropZone,
    EmptyState,
    FlowLayout,
    FormField,
    GridItem,
    Icon,
    IconButton,
    ImageViewer,
    InfoBar,
    ItemBadge,
    LinkButton,
    LoadingOverlay,
    Menu,
    NavigationView,
    Page,
    PageResult,
    PasswordInput,
    ProgressBar,
    ProgressRing,
    RadioGroup,
    Row,
    ScrollArea,
    SearchBox,
    SegmentedControl,
    Separator,
    SettingsCard,
    SettingsExpander,
    SettingsRow,
    Slider,
    Spacer,
    StatusBar,
    Switch,
    Text,
    TextArea,
    TextInput,
    ThemeManager,
    TileBadge,
    TitleBar,
    Toaster,
    Tooltip,
    ViewerItem,
    VirtualGrid,
    VirtualList,
    set_area_style,
    set_window_mica,
    themed_icon,
)
from vgforma_ui.data.provider import ListItem
from vgforma_ui.gallery.search_example import search_example_page
from vgforma_ui.gallery.settings_example import settings_example_page
from vgforma_ui.gallery.sidebar_examples import fintrack_example, grove_example, tessera_example


def tr(message: str) -> str:
    return QCoreApplication.translate("VGFormaGallery", message)


class _SyntheticDesigns:
    """100,000 made-up rows, generated on demand (nothing is held in memory up front)."""

    def __init__(self, count: int = 100_000) -> None:
        self._count = count

    def total(self) -> int:
        return self._count

    def fetch(self, offset: int, limit: int) -> list[ListItem]:
        end = min(offset + limit, self._count)
        return [ListItem(i, tr("Design D-{:06d}").format(i),
                         tr("Category {} · {} KB").format(i % 12 + 1, (i * 37) % 900 + 100))
                for i in range(offset, end)]


def _scroll(widget: QWidget) -> ScrollArea:
    return ScrollArea(widget, axis="both")


def scroll_page() -> QWidget:
    paragraph = tr("Each collection keeps its own folders, categories and search history. ")
    notes = ScrollArea(Column(*(Text(f"{n}. " + paragraph) for n in range(1, 16)), gap=2, padding=2))
    notes.setFixedHeight(220)
    notes.setAccessibleName(tr("Collection notes"))
    filters = ScrollArea(Row(*(Button(tr("Filter {}").format(n), variant="soft") for n in range(1, 21)), gap=2),
                         axis="horizontal")
    accent = ScrollArea(Column(*(Text(f"{n}. " + paragraph) for n in range(1, 16)), gap=2, padding=2),
                        style={"fill": "accent", "background": "accent/10", "thickness": 8, "radius": 4})
    accent.setFixedHeight(180)
    accent.setAccessibleName(tr("Styled notes"))
    return Column(
        Text(tr("Scroll area"), variant="title"),
        Text(tr("Themed scrollbars around any content, reachable from the keyboard."), variant="muted"),
        Card(Text(tr("Text only"), variant="heading"),
             Text(tr("Nothing inside takes focus, so Tab stops on the area: arrows, Page Down, Home and End."),
                  variant="muted"), notes),
        Card(Text(tr("Sideways"), variant="heading"), filters),
        Card(Text(tr("Its own scrollbar"), variant="heading"), accent),
        Spacer(), gap=4,
    )


def flow_page() -> QWidget:
    def toolbar() -> QWidget:
        host = QWidget()
        flow = FlowLayout(host, gap=2)
        flow.addWidget(Button(tr("New folder"), icon="folder"))
        flow.addWidget(Button(tr("Import files"), icon="upload", variant="secondary"))
        flow.addWidget(Button(tr("Export selection"), icon="download", variant="secondary"))
        flow.addWidget(Button(tr("Manage access"), icon="settings", variant="secondary"))
        return host

    narrow = Card(Text(tr("Narrow toolbar"), variant="heading"), toolbar())
    narrow.setMaximumWidth(320)
    return Column(
        Text(tr("Flow layout"), variant="title"),
        Text(tr("Resize the window to wrap the toolbar to the next line.")),
        Card(Text(tr("Toolbar"), variant="heading"), toolbar()),
        Row(narrow, Spacer()),
        Spacer(),
        gap=4,
    )


def notifications_page() -> QWidget:
    bars = (
        InfoBar(tr("Indexing is paused"), message=tr("New photos will be picked up when you resume."),
                action=tr("Resume")),
        InfoBar(tr("Backup finished"), tone="success"),
        InfoBar(tr("This folder is offline"), tone="warning", action=tr("Try again"),
                message=tr("Reconnect the drive to search the photos in it.")),
        InfoBar(tr("Could not read 3 files"), tone="danger", closable=False,
                message=tr("They may be open in another program. The rest of the folder was indexed.")),
    )
    restore = Button(tr("Show dismissed bars"), variant="outline")
    restore.clicked.connect(lambda: [bar.show() for bar in bars if bar.isHidden()])
    page = Column(
        Text(tr("Notifications"), variant="title"),
        Text(tr("An InfoBar is part of the page and stays until it is dismissed."), variant="muted"),
        Column(*bars, gap=2), Row(restore, Spacer()),
        Text(tr("Toasts"), variant="heading"),
        Text(tr("A toast appears in a corner for something that just happened. It waits while the pointer is over "
                "it, and stays if it has an action or reports an error."), variant="muted"),
        gap=4,
    )
    toasters: list[Toaster] = []

    def toaster() -> Toaster:
        # Created on first use, once the page is in a window: toasts belong to the window, not the scrolling page.
        if not toasters:
            window = page.window()
            toasters.append(Toaster(window.centralWidget() if isinstance(window, QMainWindow) else window))
        return toasters[0]

    samples = (
        ("Information", {"title": "Update downloaded", "message": "It installs the next time you start the app."}),
        ("Success", {"title": "Backup finished", "tone": "success"}),
        ("Warning", {"title": "Disk is almost full", "tone": "warning", "message": "4 GB left on drive D."}),
        ("Error", {"title": "Upload failed", "tone": "danger", "message": "Check the connection and try again."}),
        ("With Undo", {"title": "3 photos moved", "tone": "success", "action": "Undo"}),
    )
    row = Row(gap=2)
    for label, options in samples:
        button = Button(tr(label), variant="outline")

        def raise_toast(_checked: bool = False, options=options) -> None:
            texts = {key: tr(value) if key != "tone" else value for key, value in options.items()}
            toaster().show_toast(texts.pop("title"), **texts)

        button.clicked.connect(raise_toast)
        row.add(button)
    row.add(Spacer())
    page.add(row)
    page.add(Spacer())
    return page


def buttons_page() -> QWidget:
    col = Column(Text(tr("Buttons"), variant="title"), gap=4)
    for size in ("sm", "md", "lg"):
        row = Row(gap=2, align="center")
        for variant in ("primary", "secondary", "outline", "ghost", "danger"):
            row.add(Button(tr(variant.title()), variant=variant, size=size))
        row.add(Spacer())
        col.add(Column(Text(tr("Size {}").format(size), variant="caption"), row, gap=1))
    disabled = Row(*(Button(tr(v.title()), variant=v) for v in ("primary", "secondary", "outline", "ghost", "danger")),
                   Spacer(), gap=2)
    for i in range(disabled.box().count()):
        item = disabled.box().itemAt(i)
        if item.widget():
            item.widget().setEnabled(False)
    col.add(Column(Text(tr("Disabled"), variant="caption"), disabled, gap=1))

    save = Button(tr("Save changes"), variant="primary")
    status = Text(tr("Press the button: it stays the same size and ignores clicks while busy."), variant="muted")
    stop = Button(tr("Stop"), variant="outline")
    save.clicked.connect(lambda: (save.set_loading(True), status.setText(tr("Saving…"))))
    stop.clicked.connect(lambda: (save.set_loading(False), status.setText(tr("Stopped."))))
    col.add(Card(Row(save, stop, Spacer(), gap=2), status, header=tr("Busy state")))
    col.add(Spacer())
    return col


def dialogs_page() -> QWidget:
    result = Text(tr("Nothing opened yet."), variant="muted")
    outcomes = {"primary": "Confirmed.", "secondary": "Chose the second option.", "cancel": "Cancelled."}

    def message() -> ContentDialog:
        return ContentDialog(tr("Update installed"), page.window(), cancel_text="",
                             message=tr("The new version starts the next time you open the app."))

    def form() -> ContentDialog:
        dialog = ContentDialog(tr("Rename collection"), page.window(), primary_text=tr("Rename"))
        name = TextInput(tr("Summer catalogue"))
        dialog.set_content(FormField(tr("Name"), name, help=tr("Rename is available once there is a name.")))
        name.textChanged.connect(lambda text: dialog.set_primary_enabled(bool(text.strip())))
        return dialog

    def save() -> ContentDialog:
        return ContentDialog(tr("Save your changes?"), page.window(), primary_text=tr("Save"),
                             secondary_text=tr("Don't save"),
                             message=tr("You edited the tags on 12 photos and have not saved them."))

    def danger() -> ContentDialog:
        return ConfirmDialog(tr("Remove this folder?"), page.window(), confirm_text=tr("Remove folder"), danger=True,
                             message=tr("Its 4,210 photos will no longer appear in search. The files stay on your "
                                        "disk."))

    def typed() -> ContentDialog:
        return ConfirmDialog(tr("Rebuild the whole index?"), page.window(), confirm_text=tr("Rebuild"), danger=True,
                             type_to_confirm="REINDEX",
                             message=tr("Every photo will be read again. On a large library this takes hours, and "
                                        "search is incomplete until it finishes."))

    def show(build) -> None:
        dialog = build()

        def closed(_code: int) -> None:
            result.setText(tr(outcomes[dialog.choice()]))
            dialog.deleteLater()

        dialog.finished.connect(closed)
        dialog.open()

    page = Column(
        Text(tr("Dialogs"), variant="title"),
        Text(tr("For something that must be answered before going on. A dangerous confirmation opens with Cancel "
                "focused, and the riskiest ones ask the user to type a word first."), variant="muted"),
        gap=4,
    )
    for label, build in (("Message", message), ("Form", form), ("Save changes", save),
                         ("Remove a folder", danger), ("Rebuild the index", typed)):
        button = Button(tr(label), variant="outline")
        button.clicked.connect(lambda _checked=False, build=build: show(build))
        page.add(Row(button, Spacer()))
    page.add(result)
    page.add(Spacer())
    return page


_STYLED = {
    "outer": {
        "background": "#EDE9FE", "border": "#7C3AED", "border_width": 2, "radius": 22, "padding": "spacing.6",
        "states": {"hover": {"border": "#4C1D95"}},
        "modes": {"dark": {"background": "#2E1065", "border": "#A78BFA",
                           "states": {"hover": {"border": "#DDD6FE"}}}},
    },
    "inner": {
        "background": "success/12", "border": "success", "radius": 6,
    },
    "ring": {
        "fill": "#7C3AED", "diameter": 132, "thickness": 8,
        "modes": {"dark": {"fill": "#A78BFA"}},
    },
    "dark_card": {"background": "#1E1B4B", "border": "#4338CA", "radius": 16},
    "brand": {"background": "#7C3AED", "radius": 22},
    "sunny": {"background": "#FDE68A", "border": "#D97706"},
    "tinted": {"background": "danger/10", "foreground": "danger", "border": "danger/40"},
    "disabled": {"background": "#7C3AED", "radius": 22},
}


_LOOK = "gallery-brand"
_LOOK_STYLES = {
    "Button": {"background": "#0F766E", "radius": 999},
    "Card": {"background": "#F0FDFA", "border": "#0F766E", "radius": 16,
             "modes": {"dark": {"background": "#042F2E", "border": "#2DD4BF"}}},
    "ProgressRing": {"fill": "#0F766E", "modes": {"dark": {"fill": "#2DD4BF"}}},
}


def _looks_demo() -> tuple[QWidget, Callable[[bool], None]]:
    manager = ThemeManager.instance()
    if manager is not None and _LOOK not in manager._looks:
        manager.register_look(_LOOK, _LOOK_STYLES)
    ring = ProgressRing(label=tr("Ring with the same look"))
    ring.setValue(60)
    named = [Button(tr("Same look"), icon="check"), Button(tr("Same look, red"), icon="delete"), ring]
    named[1].set_style_overrides({"background": "#B91C1C"})
    look_card = Card(Text(tr("One look, defined once"), variant="heading"),
                     Text(tr('Each of these says look="gallery-brand". The red button changes one thing on top.'),
                          variant="muted"),
                     Row(*named, Spacer(), gap=3, align="center"))
    area = Card(Text(tr("One area"), variant="heading"),
                Text(tr("None of these buttons has a style. The card around them styles every button inside it."),
                     variant="muted"),
                Row(Button(tr("New"), icon="add"), Button(tr("Share"), icon="share"),
                    Button(tr("Download"), icon="download"), Spacer(), gap=3))

    def apply(styled: bool) -> None:
        for widget in (look_card, *named):
            widget.set_look(_LOOK if styled and manager is not None else None)
        named[1].set_style_overrides({"background": "#B91C1C"} if styled else None)
        set_area_style(area, {"Button": {"background": "#1E3A8A", "radius": 999}} if styled else None)

    return Column(look_card, area, gap=4), apply


_PLUM = "#7C3AED"
_AREA_STYLES = {
    "TextInput": {"border": _PLUM, "radius": 999, "border_width": 2},
    "ComboBox": {"border": _PLUM, "radius": 999, "fill": _PLUM},
    "Switch": {"fill": _PLUM},
    "Checkbox": {"fill": _PLUM, "radius": 9},
    "RadioGroup": {"fill": _PLUM},
    "Slider": {"fill": _PLUM, "thumb": "#EDE9FE", "border": _PLUM, "thickness": 6},
    "ProgressBar": {"fill": _PLUM, "thickness": 10},
    "SegmentedControl": {"fill": _PLUM, "radius": 999},
    "Badge": {"fill": _PLUM},
    "IconButton": {"background": "#7C3AED1F", "foreground": _PLUM, "radius": 999},
    "LinkButton": {"foreground": _PLUM},
    "InfoBar": {"fill": _PLUM, "radius": 18},
    "Separator": {"fill": "#7C3AED66", "thickness": 2},
}


def _controls_demo() -> tuple[QWidget, Callable[[bool], None]]:
    name = TextInput(tr("Summer catalogue"))
    folder = ComboBox(tr("Folder"), [tr("All folders"), tr("Catalogue"), tr("Studio")])
    view = SegmentedControl(tr("View"))
    for key, label in (("grid", tr("Grid")), ("list", tr("List")), ("map", tr("Map"))):
        view.add_item(key, label)
    bar = ProgressBar(label=tr("Upload"), size="md")
    bar.setValue(68)
    size = Slider(tr("Thumbnail size"), value=60)
    switch = Switch(tr("Notify me"), checked=True)
    check = Checkbox(tr("Include subfolders"), state=Qt.CheckState.Checked)
    area = Card(
        Text(tr("Every component takes it"), variant="heading"),
        Text(tr("One set_area_style() call on this card. Nothing inside has a style of its own."), variant="muted"),
        Row(name, folder, gap=3),
        Row(view, Badge(tr("12 new"), tone="accent"), IconButton("heart", tr("Favourite")),
            LinkButton(tr("Read more"), icon="external-link"), Spacer(), gap=3, align="center"),
        Row(switch, check, Spacer(), gap=6, align="center"),
        size, bar, Separator(), InfoBar(tr("Indexing is paused"), closable=False),
    )
    dark = Card(
        Text(tr("Labels follow a dark card"), variant="heading"),
        Row(Checkbox(tr("Keep originals"), state=Qt.CheckState.Checked), Switch(tr("Back up nightly"), checked=True),
            Spacer(), gap=6, align="center"),
        RadioGroup(tr("Quality"), [("high", tr("High")), ("small", tr("Smaller files"))]),
    )

    def apply(styled: bool) -> None:
        set_area_style(area, _AREA_STYLES if styled else None)
        dark.set_style_overrides(_STYLED["dark_card"] if styled else None)

    return Column(area, dark, gap=4), apply


def styling_page() -> QWidget:
    looks, apply_looks = _looks_demo()
    controls, apply_controls = _controls_demo()
    inner = Card(Text(tr("Inner card"), variant="heading"),
                 Text(tr("Has its own style. Nothing from the outer card reaches it."), variant="muted"))
    outer = Card(Text(tr("Outer card"), variant="heading"),
                 Text(tr("Point at it: the border changes. Switch to dark: it has its own dark colours."),
                      variant="muted"), inner)
    ring = ProgressRing(label=tr("Styled ring"), size="lg", show_text=True)
    ring.setValue(72)
    dark_card = Card(Text(tr("A dark card"), variant="heading"),
                     Text(tr("Only a background was given. The text turned light by itself."), variant="muted"))
    buttons = {
        "brand": Button(tr("One colour given"), icon="save"),
        "sunny": Button(tr("Light background"), icon="sun"),
        "tinted": Button(tr("Tint"), variant="outline", icon="delete"),
        "disabled": Button(tr("Disabled")),
    }
    buttons["disabled"].setEnabled(False)
    targets = {"outer": outer, "inner": inner, "ring": ring, "dark_card": dark_card, **buttons}

    code = Text("", variant="code", selectable=True)

    def apply(styled: bool) -> None:
        apply_looks(styled)
        apply_controls(styled)
        for key, widget in targets.items():
            widget.set_style_overrides(_STYLED[key] if styled else None)
        code.setText(
            "Card(style={'background': '#EDE9FE', 'border': '#7C3AED', 'radius': 22,\n"
            "            'states': {'hover': {'border': '#4C1D95'}},\n"
            "            'modes': {'dark': {'background': '#2E1065'}}})\n\n"
            "Card(style={'background': 'success/12', 'border': 'success', 'radius': 6})\n\n"
            "ProgressRing(style={'fill': '#7C3AED', 'diameter': 132, 'thickness': 8})\n\n"
            "Card(style={'background': '#1E1B4B', 'border': '#4338CA', 'radius': 16})\n\n"
            "Button('One colour given', style={'background': '#7C3AED', 'radius': 22})\n"
            "Button('Light background', style={'background': '#FDE68A', 'border': '#D97706'})\n"
            "Button('Tint', style={'background': 'danger/10', 'foreground': 'danger', 'border': 'danger/40'})"
            if styled else tr("No overrides: everything follows the theme."))

    switch = Switch(tr("Apply per-widget styles"), checked=True)
    switch.toggled.connect(apply)
    apply(True)
    row = Row(outer, ring, gap=6, align="center")
    row.box().setStretch(0, 1)
    return Column(
        Text(tr("Styling"), variant="title"),
        Text(tr("A theme restyles every widget of a kind. style= restyles one widget. High contrast keeps its own "
                "colours and applies only the sizes."), variant="muted"),
        Row(switch, Spacer()), row, dark_card, Row(*buttons.values(), Spacer(), gap=3, align="center"),
        looks, controls, Card(code), Spacer(), gap=4,
    )


def empty_states_page() -> QWidget:
    cases = (
        EmptyState(tr("No photos match"), icon="search", message=tr("Try fewer words, or search every folder."),
                   action=tr("Clear search"), secondary_action=tr("Search all folders")),
        EmptyState(tr("Add your first folder"), icon="folder-add",
                   message=tr("Photos stay where they are. The app only reads them to make them searchable."),
                   action=tr("Add folder")),
        EmptyState(tr("Nothing to review"), icon="success", message=tr("New duplicates will appear here.")),
    )
    page = Column(Text(tr("Empty states"), variant="title"),
                  Text(tr("Shown where content would be, with the reason and a way forward."), variant="muted"), gap=4)
    for case in cases:
        card = Card(case)
        page.add(card)
    page.add(Spacer())
    return page


def _rings() -> QWidget:
    row = Row(gap=6, align="center")
    for size in ("sm", "md", "lg"):
        ring = ProgressRing(label=tr("Loading photos"), size=size)
        ring.setRange(0, 0)
        row.add(ring)
    done = ProgressRing(label=tr("Photos indexed"), size="lg", show_text=True)
    done.setValue(64)
    off = ProgressRing(label=tr("Paused"), size="lg", show_text=True)
    off.setValue(30)
    off.setEnabled(False)
    row.add(done)
    row.add(off)
    row.add(Spacer())
    return Card(Text(tr("Rings"), variant="heading"),
                Text(tr("Busy in three sizes, then 64% done, then disabled."), variant="muted"), row)


def progress_page() -> QWidget:
    finished = ProgressBar(label=tr("Files imported"), show_text=True)
    finished.setValue(64)
    waiting = ProgressBar(label=tr("Checking for new files"), show_text=True)
    waiting.setRange(0, 0)

    start = Button(tr("Start import"))
    collection = TextInput(placeholder=tr("Collection name"))
    collection.setAccessibleName(tr("Collection name"))
    overlay = LoadingOverlay(
        Card(Row(Icon("folder", role="accent"), Text(tr("Import files"), variant="heading"), gap=2, align="center"),
             Text(tr("Add files to a collection and create previews for browsing."), variant="muted"),
             collection, Checkbox(tr("Create thumbnail previews")), Checkbox(tr("Skip existing files")),
             Row(start, Spacer(), align="center")),
        icon="download",
    )
    result = Text(tr("Ready"), variant="muted")
    clock = QTimer(overlay)
    clock.setInterval(70)
    ticks = 0

    def run() -> None:
        nonlocal ticks
        ticks = 0
        result.setText("")
        overlay.begin(
            tr("Importing files"), detail=tr("Checking the selected collection."), cancellable=True,
            steps=(tr("Check collection"), tr("Create previews"), tr("Update index")),
        )
        clock.start()

    def advance() -> None:
        nonlocal ticks
        ticks += 1
        if overlay.is_cancelling():
            if ticks >= 6:
                clock.stop()
                overlay.finish()
                result.setText(tr("Import cancelled"))
            return
        if ticks == 8:
            overlay.set_step(2)
        if 8 <= ticks < 56:
            completed = ticks - 8
            overlay.set_progress(completed, maximum=48)
            overlay.set_message(tr("Importing files"), detail=tr("{} of {} previews created").format(completed, 48))
        if ticks == 56:
            overlay.set_step(3, detail=tr("Making the imported files available for search."))
        if ticks >= 66:
            clock.stop()
            overlay.finish()
            result.setText(tr("Import completed"))

    def cancel() -> None:
        nonlocal ticks
        ticks = 0

    clock.timeout.connect(advance)
    start.clicked.connect(run)
    overlay.cancel_requested.connect(cancel)
    return Column(
        Text(tr("Progress"), variant="title"),
        Card(Text(tr("Files imported"), variant="heading"), finished,
             Text(tr("Checking for new files"), variant="muted"), waiting),
        _rings(),
        overlay,
        result,
        Spacer(),
        gap=4,
    )


def choices_page() -> QWidget:
    binary = Checkbox(tr("Include subfolders"))
    mixed = Checkbox(tr("Select all results"), tristate=True, state=Qt.CheckState.PartiallyChecked)
    unavailable = Checkbox(tr("Include archived results"), state=Qt.CheckState.Checked)
    unavailable.setEnabled(False)
    options = RadioGroup(tr("Default view"), [
        ("grid", tr("Grid")), ("list", tr("List")), ("details", tr("Details")),
    ])
    options.button("details").setEnabled(False)
    Tooltip(binary, tr("Search inside folders nested under each selected folder."))
    Tooltip(mixed, tr("The dash indicates that only some results are selected."))
    return Column(
        Text(tr("Choices"), variant="title"),
        Text(tr("Hover or Tab to a checkbox for help. Use arrow keys to change the view."), variant="muted"),
        Card(Column(binary, mixed, unavailable, gap=1)),
        Card(options),
        Spacer(),
        gap=4,
    )


def sliders_page() -> QWidget:
    zoom = Slider(tr("Thumbnail size"), minimum=64, maximum=320, value=144, suffix=" px")
    zoom.setSingleStep(8)
    zoom.setPageStep(32)
    live = Text(tr("144 px"))
    live.setWordWrap(False)
    live.ensurePolished()
    live.setMinimumWidth(live.fontMetrics().horizontalAdvance("888 px"))
    committed = Text(tr("Applied size: 144 px"), variant="muted")
    zoom.valueChanged.connect(lambda value: live.setText(f"{value} px"))
    zoom.value_committed.connect(lambda value: committed.setText(tr("Applied size: {} px").format(value)))
    cutoff = Slider(tr("Match threshold"), value=75, suffix="%")
    cutoff.setTickInterval(10)
    cutoff.setTickPosition(Slider.TickPosition.TicksBelow)
    percent = Text(tr("75%"))
    percent.setWordWrap(False)
    percent.ensurePolished()
    percent.setMinimumWidth(percent.fontMetrics().horizontalAdvance("100%"))
    cutoff.valueChanged.connect(lambda value: percent.setText(f"{value}%"))
    disabled = Slider(tr("Locked value"), value=40)
    disabled.setEnabled(False)
    return Column(
        Text(tr("Sliders"), variant="title"),
        Text(tr("Drag or use the arrow keys. Home and End jump to the limits."), variant="muted"),
        Card(Row(zoom, live), committed, header=tr("Thumbnail size")),
        Card(Row(cutoff, percent), header=tr("Match threshold")),
        Card(disabled, header=tr("Locked value")),
        Spacer(), gap=4,
    )


def switches_page(theme: ThemeManager) -> QWidget:
    previews = Switch(tr("Show thumbnail previews"), checked=True)
    cache = Switch(tr("Keep previews in memory"))
    previews.toggled.connect(cache.setEnabled)
    locked_on = Switch(tr("Local storage"), checked=True)
    locked_off = Switch(tr("Cloud sync"))
    for switch in (locked_on, locked_off):
        switch.setEnabled(False)
    motion = Switch(tr("Reduce motion"), checked=theme.snapshot.reduced_motion)
    motion.toggled.connect(theme.set_reduced_motion)
    return Column(
        Text(tr("Switches"), variant="title"),
        Text(tr("Click a label or press Space to change a setting."), variant="muted"),
        Card(previews, cache, header=tr("Previews")),
        Card(locked_on, locked_off, header=tr("Managed preferences")),
        Card(motion, Text(tr("Applies to the entire gallery."), variant="muted"), header=tr("Motion")),
        Spacer(), gap=4,
    )


def search_page() -> QWidget:
    hero = SearchBox(tr("Search designs"), placeholder=tr("Describe it or type a code"), size="lg",
                     action=tr("Search"))
    modes = Menu(parent=hero)
    for mode in (tr("Smart"), tr("Code or name"), tr("Text on the image"), tr("AI description")):
        action = modes.add_item(mode)
        action.triggered.connect(lambda _checked=False, text=mode: hero.set_chip(text, modes))
    hero.set_chip(tr("Smart"), modes)
    hero.add_icon_action("camera", tr("Search by photo"))

    live = Text(tr("Start typing."), variant="muted")
    asked = Text(tr("Press Enter or the Search button."), variant="muted")
    hero.query_changed.connect(
        lambda q: live.setText(tr("query_changed: {}").format(q) if q else tr("query_changed: cleared")))
    hero.search_requested.connect(lambda q: asked.setText(tr("search_requested: {}").format(q)))

    off = SearchBox(tr("Search is unavailable"), action=tr("Search"))
    off.setEnabled(False)
    return Column(
        Text(tr("Search"), variant="title"),
        Text(tr("One field, from a quiet filter to the large box on a start screen."), variant="muted"),
        Card(Text(tr("Start screen"), variant="heading"),
             Text(tr("A mode chip, a photo button and a Search button inside the field."), variant="muted"),
             hero, live, asked),
        Card(Text(tr("Sizes"), variant="heading"),
             SearchBox(tr("Filter folders"), size="sm"), SearchBox(tr("Search history"), size="md"),
             SearchBox(tr("Search everything"), size="lg")),
        Card(Text(tr("Disabled"), variant="heading"), off),
        Spacer(), gap=4,
    )


def drop_page() -> QWidget:
    photos = DropZone(tr("Drop photos here"), message=tr("PNG or JPG, up to 3 files. Ctrl+V pastes too."),
                      button_text=tr("Choose photos"), icon="image", extensions=(".png", ".jpg", ".jpeg"),
                      max_items=3)
    taken = Text(tr("Nothing added yet."), variant="muted")
    refused = Text(tr("Nothing refused."), variant="muted")

    def names(paths: list[str]) -> str:
        return ", ".join(path.replace("\\", "/").rsplit("/", 1)[-1] or tr("a web link") for path in paths)

    photos.paths_selected.connect(lambda p: taken.setText(tr("paths_selected: {}").format(names(p))))
    photos.paths_rejected.connect(lambda p: refused.setText(tr("paths_rejected: {}").format(names(p))))
    photos.image_pasted.connect(
        lambda image: taken.setText(tr("image_pasted: {} x {}").format(image.width(), image.height())))

    folder = DropZone(tr("Drop a folder to add it to the library"), accept="folders",
                      button_text=tr("Choose folder"), icon="folder-add", max_items=1)
    off = DropZone(tr("Adding photos is unavailable"), message=tr("Finish indexing first."))
    off.setEnabled(False)
    return Column(
        Text(tr("Drop zone"), variant="title"),
        Text(tr("Files or folders by drag and drop, a dialog or the clipboard. The app gets paths."), variant="muted"),
        Card(Text(tr("Photos"), variant="heading"),
             Text(tr("Drag a PDF over it to see a refusal, or more than three photos to see the limit."),
                  variant="muted"),
             photos, taken, refused),
        Card(Text(tr("Folder"), variant="heading"), folder),
        Card(Text(tr("Disabled"), variant="heading"), off),
        Spacer(), gap=4,
    )


def inputs_page() -> QWidget:
    name = TextInput(placeholder=tr("e.g. Spring collection"), clearable=True)
    code = TextInput(placeholder=tr("D-000123"))
    code_field = FormField(tr("Design code"), code, help=tr("Letters, digits and dashes."), required=True)

    def check(text: str) -> None:
        bad = bool(text) and not all(ch.isalnum() or ch == "-" for ch in text)
        code_field.set_error(tr("Use only letters, digits and dashes.") if bad else None)

    code.textChanged.connect(check)
    disabled = TextInput(tr("Read-only value"))
    disabled.setReadOnly(True)
    off = TextInput(tr("Disabled"))
    off.setEnabled(False)
    locked = PasswordInput("not editable now")
    locked.setEnabled(False)
    return Column(
        Text(tr("Inputs"), variant="title"),
        Card(FormField(tr("Collection name"), name, help=tr("Shown in search results.")), code_field,
             FormField(tr("Library path"), disabled, help=tr("Read-only.")), FormField(tr("Licence key"), off),
             header=tr("Form fields")),
        Row(*(TextInput(placeholder=tr("Size {}").format(s), size=s) for s in ("sm", "md", "lg")),
            gap=2, align="center"),
        Card(FormField(tr("Notes"), TextArea(placeholder=tr("Anything the workshop should know"), rows=3,
                                             max_length=120), help=tr("Type past 120 characters to see the limit.")),
             header=tr("Text area")),
        Card(FormField(tr("Secret key"), PasswordInput("correct horse battery"),
                       help=tr("The eye shows it. Leaving the page hides it again.")),
             FormField(tr("Locked key"), locked), header=tr("Password")),
        Spacer(),
        gap=4,
    )


def text_page() -> QWidget:
    return Column(
        Text(tr("Text"), variant="display"),
        Text(tr("Title text"), variant="title"),
        Text(tr("Heading text"), variant="heading"),
        Text(tr("Body text wraps to the available width. ") * 4),
        Text(tr("Muted text for secondary information."), variant="muted"),
        Text(tr("Caption text for hints and metadata."), variant="caption"),
        Text(tr("Error text for validation messages."), variant="error"),
        Separator(),
        Text(tr("<b>Plain text by default:</b> tags are shown, not run.")),
        Spacer(),
        gap=3,
    )


def list_page() -> QWidget:
    view = VirtualList(_SyntheticDesigns())
    info = Text(tr("100,000 synthetic rows, fetched 200 at a time and painted by a delegate."), variant="muted")
    picked = Text(tr("Press Enter or double-click a row."), variant="caption")
    view.item_activated.connect(lambda item: picked.setText(tr("Opened {} (id {})").format(item.title, item.id)))
    col = Column(Text(tr("Virtual list"), variant="title"), info, gap=3)
    col.add(view, 1)
    col.add(picked)
    return col


class _SlowDesigns:
    """100,000 names behind a 400 ms delay, standing in for a database or a server."""

    def __init__(self, text: str, fail_next: Callable[[], bool]) -> None:
        self._text = text.lower()
        self._fail_next = fail_next

    def fetch_page(self, offset: int, limit: int, cancel: CancelToken) -> PageResult:
        if cancel.wait(0.4):
            return PageResult([])
        if self._fail_next():
            raise ConnectionError("the catalog did not answer")
        ids = range(100_000)
        matches = [i for i in ids if self._text in f"design {i:05d}"] if self._text else ids
        rows = [ListItem(i, f"Design {i:05d}") for i in matches[offset:offset + limit]]
        return PageResult(rows, total=len(matches))


def async_list_page() -> QWidget:
    fail = threading.Event()

    def fail_once() -> bool:
        if not fail.is_set():
            return False
        fail.clear()
        return True

    view = VirtualList()
    search = SearchBox(tr("Filter designs"), placeholder=tr("Filter, e.g. 123"))
    switch = Switch(tr("Make the next request fail"))
    retry = Button(tr("Retry"), variant="secondary")
    retry.setEnabled(False)
    state = Text(variant="caption")

    def show_state() -> None:
        error = view.error()
        retry.setEnabled(error is not None)
        loaded = view.list_model().loaded_count()
        total = view.total()
        if error is not None:
            state.setText(tr("Could not load: {}. {} rows kept.").format(error, loaded))
        elif view.is_loading():
            state.setText(tr("Loading… {} rows so far").format(loaded))
        elif total is not None:
            state.setText(tr("{:,} designs, {:,} loaded").format(total, loaded))
        else:
            state.setText(tr("{} rows loaded").format(loaded))

    def arm(on: bool) -> None:
        fail.set() if on else fail.clear()

    def failed(_error: object) -> None:
        switch.setChecked(False)
        show_state()

    view.loading_changed.connect(lambda _loading: show_state())
    view.load_failed.connect(failed)
    view.total_changed.connect(lambda _total: show_state())
    empty = EmptyState(tr("No designs found"), message=tr("Try a shorter number."), icon="search",
                       action=tr("Clear filter"))
    empty.action_triggered.connect(search.clear)
    view.set_empty_widget(empty)
    switch.toggled.connect(arm)
    retry.clicked.connect(lambda: (view.retry(), show_state()))
    search.query_changed.connect(lambda text: view.set_provider(_SlowDesigns(text, fail_once)))
    view.set_provider(_SlowDesigns("", fail_once))
    show_state()

    info = Text(tr("Every page takes 400 ms to arrive. Scroll, type or switch pages while it loads: the window stays "
                   "responsive, and results from an older filter never appear."), variant="muted")
    col = Column(Text(tr("Async list"), variant="title"), info, search,
                 Row(switch, Spacer(), retry, gap=2, align="center"), gap=3)
    col.add(view, 1)
    col.add(state)
    return col


class _GridDesigns:
    """100,000 tiles whose pictures are drawn on demand, standing in for a photo catalog."""

    def total(self) -> int:
        return 100_000

    def fetch(self, offset: int, limit: int) -> list[GridItem]:
        kinds = ("Rings", "Earrings", "Pendants", "Bangles")
        rows = []
        for i in range(offset, min(offset + limit, 100_000)):
            badges: tuple[TileBadge, ...] = ()
            if i % 7 == 0:
                badges = (TileBadge("Strong 92%", color="#E5B869"),)
            elif i % 13 == 1:
                badges = (TileBadge("Confirmed", color="#7C3AED"),)
            elif i % 5 == 0:
                badges = (TileBadge("Likely 78%", tone="accent"),)
            if i % 11 == 3:
                badges += (TileBadge("3D", tone="info", corner="start"),)
            source = None if i % 37 == 9 else i
            rows.append(GridItem(i, f"Design {i:05d}", kinds[i % 4], source=source, badges=badges,
                                 tooltip=tr("Catalog / Design {:05d}.jpg").format(i)))
        return rows


def _draw_gem(source: object, side: int, cancel: CancelToken) -> QImage | None:
    if cancel.wait(0.04):  # pretend this is a JPEG coming off a disk
        return None
    number = int(source)  # type: ignore[call-overload]
    image = QImage(side, side, QImage.Format.Format_ARGB32_Premultiplied)
    hue = number * 47 % 360
    image.fill(QColor.fromHsl(hue, 90, 232))
    with QPainter(image) as painter:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        u = side / 10
        facets = (
            (((3, 3), (7, 3), (8.2, 4.6), (1.8, 4.6)), 165),
            (((1.8, 4.6), (5, 4.6), (5, 8)), 125),
            (((5, 4.6), (8.2, 4.6), (5, 8)), 95),
        )
        for points, lightness in facets:
            painter.setBrush(QColor.fromHsl(hue, 150, lightness))
            painter.drawPolygon(QPolygonF([QPointF(x * u, y * u) for x, y in points]))
    return image


class _DetailedDesigns(_SyntheticDesigns):
    def fetch(self, offset: int, limit: int) -> list[DetailedListItem]:
        rows = []
        for item in super().fetch(offset, limit):
            number = int(item.id)
            badges = (ItemBadge(tr("Reviewed"), "success"),) if number % 2 == 0 else (ItemBadge(tr("Queued"), "info"),)
            if number % 3 == 0:
                badges += (ItemBadge(tr("3D")),)
            rows.append(DetailedListItem(
                item.id, item.title, item.subtitle, detail=tr("Local catalog"), icon="folder",
                thumbnail=number if number % 4 else None, badges=badges,
            ))
        return rows


def detailed_list_page() -> QWidget:
    view = VirtualList(_DetailedDesigns(), item_template="detailed", thumbnail_decoder=_draw_gem)
    picked = Text(tr("Press Enter or double-click a row."), variant="caption")
    view.item_activated.connect(lambda item: picked.setText(tr("Opened {}").format(item.title)))
    page = Column(Text(tr("Detailed list"), variant="title"), gap=3)
    page.add(view, 1)
    page.add(picked)
    return page


def grid_page() -> QWidget:
    grid = VirtualGrid(_GridDesigns(), tile_width=170, decoder=_draw_gem, multi_select=True)
    grid.add_hover_action("view", tr("View larger"), icon="eye")
    grid.add_hover_action("folder", tr("Show in folder"), icon="folder")
    state = Text(tr("Enter opens, Space previews, Ctrl or Shift selects several."), variant="caption")
    size = Slider(tr("Tile size"), minimum=110, maximum=300, value=170, suffix=" px")
    size.setFixedWidth(200)
    size.valueChanged.connect(grid.set_tile_width)

    def say(message: str) -> Callable[..., None]:
        return lambda item, *_rest: state.setText(message.format(item.title))

    grid.item_activated.connect(say(tr("Opened {}")))
    grid.preview_requested.connect(say(tr("Preview of {}")))
    grid.context_requested.connect(say(tr("Context menu for {}")))
    grid.action_triggered.connect(lambda key, item: state.setText(f"{key}: {item.title}"))

    def selection_changed() -> None:
        count = len(grid.selectedIndexes())
        if count > 1:
            state.setText(tr("{} designs selected").format(count))

    grid.selectionModel().selectionChanged.connect(selection_changed)
    info = Text(tr("100,000 tiles. Only the pictures on and just below the screen are decoded, in the background, and "
                   "scrolling away cancels the rest."), variant="muted")
    col = Column(Text(tr("Virtual grid"), variant="title"), info,
                 Row(Text(tr("Tile size"), wrap=False), size, Spacer(), gap=3, align="center"), gap=3)
    col.add(grid, 1)
    col.add(state)
    return col


def _draw_sample(source: object, side: int, cancel: CancelToken) -> QImage | None:
    number, width, height, delay = source  # type: ignore[misc]
    if not width or cancel.wait(delay if not side else 0.02):
        return None
    if side:
        width, height = (side, side * height // width) if width > height else (side * width // height, side)
    image = QImage(width, height, QImage.Format.Format_RGB32)
    hue = number * 71 % 360
    image.fill(QColor.fromHsl(hue, 90, 228))
    with QPainter(image) as painter:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        u = min(width, height) / 10
        painter.translate(width / 2 - 5 * u, height / 2 - 5.5 * u)
        painter.setPen(Qt.PenStyle.NoPen)
        facets = (
            (((3, 3), (7, 3), (8.2, 4.6), (1.8, 4.6)), 165),
            (((1.8, 4.6), (5, 4.6), (5, 8)), 125),
            (((5, 4.6), (8.2, 4.6), (5, 8)), 95),
        )
        for points, lightness in facets:
            painter.setBrush(QColor.fromHsl(hue, 150, lightness))
            painter.drawPolygon(QPolygonF([QPointF(x * u, y * u) for x, y in points]))
    return image


def image_viewer_page() -> QWidget:
    def item(title: str, number: int, width: int, height: int, caption: str, delay: float = 0.05) -> ViewerItem:
        return ViewerItem(tr(title), (number, width, height, delay), preview=(number, 300, 300 * height // width, 0),
                          caption=tr(caption))

    items = [
        item("Ruby ring", 0, 2400, 1600, "Landscape"),
        item("Emerald pendant", 2, 1400, 2200, "Portrait"),
        item("Sapphire studs, slow disk", 3, 2000, 2000, "Takes two seconds: the preview shows first", 2.0),
        ViewerItem(tr("Topaz bangle, original moved"), (1, 0, 0, 0), preview=(1, 420, 300, 0)),
        ViewerItem(tr("Opal brooch, damaged file"), (5, 0, 0, 0)),
    ]
    viewer = ImageViewer(decoder=_draw_sample)
    viewer.add_action("folder", tr("Show in folder"), icon="folder")
    state = Text(tr("Wheel zooms, drag pans, double-click switches between fit and 1:1. Left and Right step."),
                 variant="caption")
    viewer.action_triggered.connect(lambda key, shown: state.setText(f"{key}: {shown.title}"))
    viewer.close_requested.connect(lambda: state.setText(tr("close_requested: a dialog would close now")))
    viewer.set_items(items)
    col = Column(Text(tr("Image viewer"), variant="title"), gap=3)
    col.add(viewer, 1)
    col.add(state)
    return col


def compare_viewer_page() -> QWidget:
    viewer = CompareViewer(decoder=_draw_sample)
    viewer.set_items(
        ViewerItem(tr("Ruby ring"), (0, 2400, 1600, 0.05), caption=tr("Reference design")),
        ViewerItem(tr("Sapphire ring"), (3, 2000, 2000, 0.12), caption=tr("Comparison design")),
    )
    page = Column(Text(tr("Compare images"), variant="title"), gap=3)
    page.add(viewer, 1)
    page.add(Text(tr("Wheel to zoom, drag or use Ctrl+Arrow to pan."), variant="caption"))
    return page


def icons_page() -> QWidget:
    samples = QWidget()
    grid = QGridLayout(samples)
    grid.setContentsMargins(0, 0, 0, 0)
    labels = []
    for i, name in enumerate(ICONS):
        label = Text(name)
        labels.append(label)
        grid.addWidget(Row(Icon(name, accessible_name=name), label, Spacer(), align="center"), *divmod(i, 3))
    status = Text(tr("Use the actions below or press Ctrl+Shift+G."), variant="muted")
    command = QAction(themed_icon("grid"), tr("Icons only"), samples)
    command.setShortcut("Ctrl+Shift+G")
    command.setCheckable(True)
    for label in labels:
        command.toggled.connect(label.setHidden)
    command.toggled.connect(lambda on: status.setText(tr("Icons only") if on else tr("Icons and names")))
    toggle = IconButton(command, tr("Icons only"))
    add = IconButton("add", tr("Add preview icon"))
    preview = Row(gap=1)

    def append_preview() -> None:
        if preview.box().count() == 5:
            for _ in range(5):
                preview.box().takeAt(0).widget().deleteLater()
        preview.add(Icon("check", role="accent", accessible_name=tr("Added")))

    add.clicked.connect(append_preview)
    disabled = IconButton("save", tr("Save"))
    disabled.defaultAction().setEnabled(False)
    return Column(Text(tr("Icons"), variant="title"), Card(samples, header=tr("Vector icons")),
                  Card(status, Row(toggle, add, disabled, preview, Spacer()), header=tr("Actions")), Spacer(), gap=3)


def tabs_page() -> QWidget:
    def strip(variant: str = "pill", size: str = "md") -> SegmentedControl:
        control = SegmentedControl(tr("Settings section"), variant=variant, size=size)
        control.add_item("general", tr("General"), icon="settings")
        control.add_item("search", tr("Search"), icon="search")
        control.add_item("folders", tr("Folders"), icon="folder")
        control.add_item("licence", tr("Licence"), enabled=False)
        return control

    def left(control: SegmentedControl) -> Row:
        return Row(control, Spacer())

    pages = QStackedWidget()
    for message in (tr("Startup, language and updates."), tr("How results are found and ordered."),
                    tr("Which folders are indexed."), tr("Plan and activation.")):
        pages.addWidget(Column(Text(message, variant="muted"), Spacer()))
    switcher = strip()
    switcher.currentChanged.connect(pages.setCurrentIndex)
    disabled = strip()
    disabled.setEnabled(False)
    dynamic = strip()
    count = Switch(tr("Show count"))
    folders = Switch(tr("Show Folders"), checked=True)
    count.toggled.connect(lambda show: dynamic.set_item_text("search", tr("Search (126)") if show else tr("Search")))
    folders.toggled.connect(lambda show: dynamic.set_item_visible("folders", show))
    return Column(
        Text(tr("Segmented control"), variant="title"),
        Card(left(switcher), pages, header=tr("Pill, switching pages")),
        Card(left(dynamic), Row(count, folders, Spacer()), header=tr("Live counts and visibility")),
        Card(left(strip("underline")), header=tr("Underline")),
        Card(left(strip(size="sm")), left(strip(size="md")), left(strip(size="lg")), header=tr("Sizes")),
        Card(left(disabled), header=tr("Disabled")),
        Spacer(), gap=4,
    )


def status_page() -> QWidget:
    idle = StatusBar()
    idle.add_item(tr("12,480 images"), icon="image")
    idle.add_item(tr("AI ready"), tone="success")
    idle.add_item(tr("Synced 4 min ago"), icon="clock")
    idle.add_link(tr("3 files skipped, view"), icon="warning")
    memory = ProgressBar(label=tr("Memory in use"))
    memory.setValue(58)
    memory.setFixedWidth(90)
    idle.addPermanentWidget(memory)
    idle.add_item(tr("Version 1.4"), side="end")

    busy = StatusBar()
    busy.add_item(tr("Indexing"), tone="busy")
    busy.add_item(tr("3,218 of 12,480"), reserve=tr("88,888 of 88,888"))
    progress = ProgressBar(label=tr("Indexing progress"))
    progress.setValue(26)
    progress.setFixedWidth(160)
    busy.addWidget(progress)
    pause = IconButton("pause", tr("Pause indexing"))
    busy.addWidget(pause)
    busy.add_item(tr("About 6 min left"), side="end")

    tones = [StatusBar() for _ in range(2)]
    tones[0].add_item(tr("Neutral"))
    tones[0].add_item(tr("Information"), tone="info")
    tones[0].add_item(tr("Success"), tone="success")
    tones[1].add_item(tr("Warning"), tone="warning")
    tones[1].add_item(tr("Error"), tone="danger")
    tones[1].add_item(tr("In progress"), tone="busy")

    message = StatusBar()
    message.add_item(tr("These items give way to the message"), tone="info")
    message.add_item(tr("This one stays"), side="end")
    show = Button(tr("Show a message for 3 seconds"), variant="outline")
    show.clicked.connect(lambda: message.showMessage(tr("Folder added to the library"), 3000))

    return Column(
        Text(tr("Status bar"), variant="title"),
        Card(idle, header=tr("Idle")),
        Card(busy, header=tr("While work runs")),
        Card(*tones, header=tr("Tones")),
        Card(message, Row(show, Spacer()), header=tr("Temporary message")),
        Spacer(), gap=4,
    )


def links_page() -> QWidget:
    status = Text(tr("Nothing opened yet."), variant="muted")

    def link(text: str, **options: str) -> LinkButton:
        button = LinkButton(text, **options)
        button.clicked.connect(lambda: status.setText(tr("Activated: {}").format(text)))
        return button

    disabled = link(tr("Unavailable"))
    disabled.setEnabled(False)
    sentence = Text(tr("Some previews could not be created."))
    sentence.setWordWrap(False)
    return Column(
        Text(tr("Links"), variant="title"),
        Card(Row(link(tr("View skipped files")), link(tr("Change folder"), icon="folder"), disabled, Spacer(),
                 gap=2), status, header=tr("Underlined on hover")),
        Card(Row(sentence, link(tr("See why"), underline="always"), Spacer(),
                 align="center"), header=tr("Next to body text")),
        Card(Row(*(link(tr("Size {}").format(size), size=size) for size in ("sm", "md", "lg")), Spacer(),
                 gap=2, align="center"), header=tr("Sizes")),
        Spacer(), gap=4,
    )


def badges_page() -> QWidget:
    tones = (("neutral", tr("Draft")), ("accent", tr("New")), ("info", tr("Syncing")), ("success", tr("Active")),
             ("warning", tr("Paused")), ("danger", tr("Expired")))

    def row(variant: str, *, enabled: bool = True) -> Row:
        badges = [Badge(text, tone=tone, variant=variant) for tone, text in tones]
        for badge in badges:
            badge.setEnabled(enabled)
        return Row(*badges, Spacer(), gap=3 if variant != "dot" else 5, align="center")

    counts = []
    for value in (3, 42, 250):
        badge = Badge("0", tone="danger", variant="solid")
        badge.set_count(value)
        counts.append(badge)
    return Column(
        Text(tr("Badges"), variant="title"),
        Card(row("soft"), header=tr("Soft")),
        Card(row("solid"), header=tr("Solid")),
        Card(row("dot"), header=tr("Dot")),
        Card(Row(*counts, Spacer(), gap=3, align="center"), header=tr("Counts")),
        Card(row("soft", enabled=False), header=tr("Disabled")),
        Spacer(), gap=4,
    )


def title_bar_sample(parent: QWidget | None = None) -> QMainWindow:
    window = QMainWindow(parent)
    window.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    window.setWindowTitle(tr("VGForma Studio"))
    window.setWindowIcon(themed_icon("image"))
    bar = TitleBar(window)
    search = TextInput(placeholder=tr("Search designs"))
    search.setAccessibleName(tr("Search designs"))
    search.setFixedWidth(260)
    bar.add_widget(search)
    bar.add_widget(Badge(tr("Trial"), tone="warning"), side="end")
    body = Column(Text(tr("Drag the empty part of the title bar."), variant="heading"),
                  Text(tr("Try double-click, resizing from the edges, Alt+Space, and hovering the maximise button "
                          "for Snap layouts."), variant="muted"), Spacer(), gap=2)
    window.setCentralWidget(Page(body))
    window.resize(860, 420)
    return window


def title_bar_page() -> QWidget:
    note = tr("The title bar holds a search box and a badge. Moving, resizing and Snap stay native.")
    if not TitleBar.is_supported():
        note = tr("This system keeps its own title bar, so the sample shows the controls in a row below it.")
    open_button = Button(tr("Open a sample window"))
    page = Column(Text(tr("Title bar"), variant="title"),
                  Card(Text(note, variant="muted"), Row(open_button, Spacer()), header=tr("Custom caption")),
                  Spacer(), gap=4)
    open_button.clicked.connect(lambda: title_bar_sample(page.window()).show())
    return page


def menus_page() -> QWidget:
    status = Text(tr("No command chosen yet."), variant="muted")

    def build(owner: QWidget) -> Menu:
        menu = Menu(parent=owner)
        menu.add_item(tr("Open"), icon="folder-open", shortcut="Ctrl+O")
        menu.add_item(tr("Rename"), icon="edit", shortcut="F2")
        menu.add_item(tr("Copy path"), icon="copy")
        sort = menu.add_submenu(tr("Sort by"), icon="sort")
        for label in (tr("Name"), tr("Date"), tr("Size")):
            sort.add_item(label)
        menu.addSeparator()
        menu.add_item(tr("Show hidden files"), checkable=True, checked=True)
        menu.add_item(tr("Delete"), icon="delete", enabled=False)
        menu.triggered.connect(lambda action: status.setText(tr("Chosen: {}").format(action.text())))
        return menu

    button = Button(tr("File actions"), variant="secondary")
    button.clicked.connect(
        lambda: button._menu.popup(button.mapToGlobal(button.rect().bottomLeft())),
    )
    button._menu = build(button)
    area = Card(Text(tr("Right-click the button below, or focus it and press Shift+F10.")), header=tr("Context menu"))
    target = Button(tr("Photo 0142.jpg"), variant="outline")
    build(target).attach_to(target)
    area.add(Row(target, Spacer()))
    return Column(Text(tr("Menus"), variant="title"), Card(Row(button, Spacer()), header=tr("Dropdown")),
                  area, status, Spacer(), gap=3)


class GalleryWindow(QMainWindow):
    def __init__(self, theme: ThemeManager) -> None:
        super().__init__()
        self.setWindowTitle(tr("VGForma UI gallery"))
        self._theme = theme
        nav = self.navigation = NavigationView(title="VGForma UI", auto_compact_width=800)
        self.stack = nav.stack
        nav.add_section(tr("Controls"))
        for name, icon, page in (
            ("Appearance", "palette", self._appearance()), ("Customize", "edit", self._customize()),
            ("Icons", "grid", icons_page()),
            ("Buttons", "button", buttons_page()), ("Links", "link", links_page()), ("Inputs", "input", inputs_page()),
            ("Search", "search", search_page()),
            ("Scroll area", "list", scroll_page()),
            ("Flow layout", "grid", flow_page()),
            ("Drop zone", "upload", drop_page()),
            ("Switches", "switch", switches_page(theme)), ("Sliders", "sliders", sliders_page()),
            ("Choices", "success", choices_page()), ("Progress", "clock", progress_page()),
            ("Text", "text", text_page()), ("Menus", "more", menus_page()),
            ("Tabs", "list", tabs_page()), ("Status", "info", status_page()), ("Badges", "tag", badges_page()),
            ("Title bar", "monitor", title_bar_page()),
            ("Notifications", "bell", notifications_page()),
            ("Empty states", "image", empty_states_page()),
            ("Dialogs", "files", dialogs_page()),
            ("Styling", "sliders", styling_page()),
        ):
            nav.add_page(name.lower(), tr(name), _scroll(page), icon=icon)
        nav.add_section(tr("Examples"))
        nav.add_page("search-screen", tr("Search screen"), search_example_page(), icon="search")
        nav.add_page("settings", tr("Settings"), settings_example_page(), icon="settings")
        nav.add_page("grove", tr("Grove sidebar"), grove_example(), icon="sidebar")
        nav.add_page("fintrack", tr("Fintrack sidebar"), fintrack_example(), icon="sidebar")
        nav.add_page("tessera", tr("Tessera sidebar"), tessera_example(), icon="sidebar")
        nav.add_section(tr("Data"))
        nav.add_page("list", tr("Virtual list"), list_page(), icon="list")
        nav.add_page("detailed-list", tr("Detailed list"), detailed_list_page(), icon="files")
        nav.add_page("async-list", tr("Async list"), async_list_page(), icon="clock")
        nav.add_page("grid", tr("Virtual grid"), grid_page(), icon="grid")
        nav.add_page("image-viewer", tr("Image viewer"), image_viewer_page(), icon="image")
        nav.add_page("compare-viewer", tr("Compare images"), compare_viewer_page(), icon="files")

        self._sidebar_preset = ComboBox(tr("Theme preset"), [tr(p.replace("-", " ").capitalize()) for p in PRESETS])
        self._sidebar_mode = ComboBox(tr("Colour mode"), [tr("System"), tr("Light"), tr("Dark")])
        for combo in (self._preset, self._sidebar_preset):
            combo.currentIndexChanged.connect(self._select_preset)
        for combo in (self._mode, self._sidebar_mode):
            combo.currentIndexChanged.connect(self._select_mode)
        theme.theme_changed.connect(self._sync_selectors)
        self._sync_selectors()
        nav.add_footer(Column(Text(tr("Theme"), variant="caption"), self._sidebar_preset,
                              Text(tr("Mode"), variant="caption"), self._sidebar_mode, gap=1))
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
                combo.setCurrentIndex(PRESETS.index(theme.theme_id) if theme.theme_id in PRESETS else -1)
        for combo in (self._mode, self._sidebar_mode):
            with QSignalBlocker(combo):
                label = tr("System")
                if theme.mode_setting == "system":
                    label = tr("System ({})").format(tr(theme.snapshot.mode.title()))
                combo.setItemText(0, label)
                combo.setCurrentIndex(("system", "light", "dark").index(theme.mode_setting))

    def _update_frame(self) -> None:
        ok = set_window_mica(self, self._mica.isChecked(), dark=self._theme.snapshot.is_dark)
        if not ok:
            self._mica.setEnabled(False)
            self._mica.setChecked(False)
            message = tr("Solid background on this platform.")
        elif self._mica.isChecked():
            message = tr("Windows controls the title bar effect and its visibility.")
        else:
            message = tr("Solid title bar requested.")
        self._frame_status.setText(message)

    def _sync_accent(self) -> None:
        name = self._theme.accent
        self._accent_picker.set_accent(name)
        self._accent_label.setText(tr(name.title()) if name else tr("Using preset colour"))
        self._restore_accent.setEnabled(name is not None)

    def _sync_density(self) -> None:
        with QSignalBlocker(self._density):
            self._density.setCurrentIndex(("compact", "normal", "comfortable").index(self._theme.snapshot.density))

    def _customize(self) -> QWidget:
        self._density = ComboBox(tr("Interface density"), [tr("Compact"), tr("Normal"), tr("Comfortable")])
        self._density.setMinimumContentsLength(15)
        self._density.setSizeAdjustPolicy(ComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self._density.currentIndexChanged.connect(self._choose_density)
        self._theme.theme_changed.connect(self._sync_density)
        self._sync_density()
        search = TextInput(placeholder=tr("Find a collection"), prefix=themed_icon("search"), clearable=True)
        search.setAccessibleName(tr("Find a collection"))
        status = Text(tr("Choose an action to preview its style."), variant="muted")
        samples = Column(gap=2)
        for variant in ("primary", "soft"):
            row = Row(gap=2)
            for label, tone in ((tr("Approve"), "success"), (tr("Review"), "warning"), (tr("Remove"), "danger")):
                button = Button(label, variant=variant, tone=tone, shape="pill" if variant == "soft" else "rounded")
                button.clicked.connect(lambda checked=False, text=label: status.setText(tr("{} selected").format(text)))
                row.add(button)
            row.add(Spacer())
            samples.add(row)
        preview = Button(tr("Preview"), appearance=ButtonAppearance(radius=10, font_weight=700))
        keep = Switch(tr("Keep"), checked=True)

        def show_preview() -> None:
            status.setText(search.text() or tr("No collection entered"))
            if not keep.isChecked():
                search.clear()

        preview.clicked.connect(show_preview)
        return Column(
            Text(tr("Customize"), variant="title"),
            Card(
                SettingsRow(tr("Default list"), ComboBox(tr("Default list"), [tr("Recent"), tr("All files")])),
                Checkbox(tr("Include archived files"), state=Qt.CheckState.Checked),
                RadioGroup(tr("Sort by"), [("name", tr("Name")), ("date", tr("Date"))]),
                Switch(tr("Show file previews"), checked=True),
                header=tr("Control styling"),
            ),
            SettingsCard(tr("Interface density"), self._density, icon="monitor",
                         description=tr("Adjust spacing and control heights across the gallery.")),
            Card(samples, status, header=tr("Button tones and shapes")),
            Card(Row(search, preview, align="center"), header=tr("Input actions and local styling"),
                 elevation="raised"),
            Card(SettingsRow(tr("Keep search text"), keep, icon="search",
                             description=tr("Turn off to clear the field when you preview.")),
                 header=tr("Composed settings")),
            Spacer(), gap=3,
        )

    def _choose_density(self, index: int) -> None:
        if index >= 0:
            self._theme.set_density(("compact", "normal", "comfortable")[index])

    def _appearance(self) -> QWidget:
        self._preset = ComboBox(tr("Design preset"), [tr(p.replace("-", " ").capitalize()) for p in PRESETS])
        self._mode = ComboBox(tr("Appearance mode"), [tr("System"), tr("Light"), tr("Dark")])
        self._mica = Switch(tr("Mica"), checked=True)
        self._frame_status = Text("", variant="muted")
        self._mica.clicked.connect(self._update_frame)
        layout = ComboBox(tr("Display layout"),
                          [tr("Duplicate displays"), tr("Extend displays"), tr("Display 1"), tr("Display 2")])
        layout.setCurrentIndex(1)
        locked = ComboBox(tr("Output"), [tr("Automatic")])
        locked.setEnabled(False)
        reset = Button(tr("Reset"), variant="secondary")
        reset.clicked.connect(lambda: layout.setCurrentIndex(1))
        preview = Button(tr("Preview"), variant="primary")
        result = Text(tr("Preview only. Your display settings stay unchanged."), variant="muted")
        for control in (self._mode, self._preset, layout, locked):
            control.setMinimumContentsLength(15)
            control.setSizeAdjustPolicy(ComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        preview.clicked.connect(lambda: result.setText(tr("Preview selected: {}").format(layout.currentText())))
        backdrop = Row(Column(Text(tr("Window backdrop")), self._frame_status, gap=1), self._mica, align="center")
        actions = Row(result, reset, preview, align="center")
        for row in (backdrop, actions):
            row.box().setStretch(0, 1)
        picker = AccentPicker(accent=self._theme.accent)
        picker.accent_changed.connect(self._theme.set_accent)
        label = Text("", variant="muted")
        restore = Button(tr("Use preset colour"), variant="secondary")
        restore.clicked.connect(lambda: self._theme.set_accent(None))

        self._accent_picker = picker
        self._accent_label = label
        self._restore_accent = restore
        self._sync_accent()
        self._theme.theme_changed.connect(self._sync_accent)
        accents = Column(picker, Row(label, Spacer(), restore, align="center"), padding=4, gap=2)
        return Column(
            Text(tr("Appearance"), variant="title"),
            SettingsExpander(tr("Choose your mode"), Column(
                SettingsRow(tr("Design preset"), self._preset),
                Separator(), SettingsRow(tr("Colour mode"), self._mode),
                padding=4, gap=2), expanded=True),
            Card(backdrop),
            SettingsExpander(tr("Accent colour"), accents, expanded=True),
            Card(Row(Text(tr("Multiple displays")), Spacer(), layout, align="center"),
                 Separator(), Row(Text(tr("Output")), Spacer(), locked, align="center"),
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
