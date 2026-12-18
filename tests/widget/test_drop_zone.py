"""DropZone."""
import pytest
from PySide6.QtCore import QMimeData, QPoint, QPointF, Qt, QUrl
from PySide6.QtGui import QDragEnterEvent, QDragLeaveEvent, QDropEvent, QGuiApplication, QImage
from PySide6.QtWidgets import QApplication, QFileDialog, QWidget

from vgforma_ui import DropZone, ThemeManager

# PySide marks every QDragEnterEvent constructor as deprecated, and there is no other way to make one.
pytestmark = pytest.mark.filterwarnings("ignore:Function. 'QDragEnterEvent:DeprecationWarning")


@pytest.fixture
def manager(qapp):
    theme = ThemeManager.install(qapp, preset="mist", mode="light")
    theme.set_reduced_motion(True)
    return theme


@pytest.fixture
def host(manager, qtbot):
    widget = QWidget()
    qtbot.addWidget(widget)
    widget.resize(700, 600)
    widget.show()
    return widget


@pytest.fixture
def files(tmp_path):
    names = {}
    for name in ("ring.png", "bangle.JPG", "pendant.jpg", "notes.pdf"):
        path = tmp_path / name
        path.write_bytes(b"x")
        names[name] = str(path)
    return names


def make(host, **kwargs):
    kwargs.setdefault("message", "PNG or JPG")
    kwargs.setdefault("extensions", (".png", ".jpg"))
    zone = DropZone("Drop photos here", host, **kwargs)
    zone.setGeometry(20, 20, 420, 260)
    zone.show()
    QApplication.processEvents()
    return zone


@pytest.fixture
def zone(host):
    return make(host)


def record(zone):
    seen = {"selected": [], "rejected": []}
    zone.paths_selected.connect(seen["selected"].append)
    zone.paths_rejected.connect(seen["rejected"].append)
    return seen


def mime(*paths):
    data = QMimeData()
    data.setUrls([p if isinstance(p, QUrl) else QUrl.fromLocalFile(p) for p in paths])
    return data


def enter(widget, data):
    event = QDragEnterEvent(QPoint(10, 10), Qt.DropAction.CopyAction, data,
                            Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    QApplication.sendEvent(widget, event)
    return event


def drop(widget, data):
    entered = enter(widget, data)
    if not entered.isAccepted() or entered.dropAction() == Qt.DropAction.IgnoreAction:
        return None  # as in Qt: no drop without an accepted drag, and sending one anyway can crash
    event = QDropEvent(QPointF(10, 10), Qt.DropAction.CopyAction, data,
                       Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    QApplication.sendEvent(widget, event)
    return event


# ---- options ----

@pytest.mark.parametrize(("kwargs", "error"), [
    ({"accept": "links"}, ValueError), ({"icon": "nope"}, ValueError), ({"max_items": 0}, ValueError),
    ({"max_items": "3"}, TypeError), ({"extensions": "png"}, TypeError), ({"extensions": ("",)}, ValueError),
])
def test_bad_options(manager, kwargs, error):
    with pytest.raises(error):
        DropZone("Drop", **kwargs)


def test_empty_title(manager):
    with pytest.raises(ValueError, match="title"):
        DropZone(" ")


def test_extensions_are_normalised(zone):
    zone.set_extensions(("PNG", ".Jpg", "jpg"))
    assert zone.extensions() == (".png", ".jpg")


def test_the_button_is_described_by_the_title(zone):
    assert zone.button.text() == "Choose files" and zone.button.accessibleDescription() == "Drop photos here"


# ---- dropping ----

def test_drop(zone, files):
    seen = record(zone)
    drop(zone, mime(files["ring.png"], files["pendant.jpg"]))
    assert seen["selected"] == [[files["ring.png"], files["pendant.jpg"]]] and seen["rejected"] == []


def test_extension_case_does_not_matter(zone, files):
    seen = record(zone)
    drop(zone, mime(files["bangle.JPG"]))
    assert seen["selected"] == [[files["bangle.JPG"]]]


def test_a_mixed_drop_takes_what_fits_and_explains_the_rest(zone, files):
    seen = record(zone)
    drop(zone, mime(files["ring.png"], files["notes.pdf"]))
    assert seen["selected"] == [[files["ring.png"]]] and seen["rejected"] == [[files["notes.pdf"]]]
    assert zone.message() == "Only PNG or JPG files can be added here."


def test_the_next_clean_drop_restores_the_message(zone, files):
    drop(zone, mime(files["notes.pdf"]))
    drop(zone, mime(files["ring.png"]))
    assert zone.message() == "PNG or JPG"


def test_set_message_restores_it_too(zone, files):
    drop(zone, mime(files["notes.pdf"]))
    zone.set_message("Try again")
    assert zone.message() == "Try again"


def test_a_file_that_is_gone_is_rejected(zone, tmp_path):
    seen = record(zone)
    drop(zone, mime(str(tmp_path / "missing.png")))
    assert seen["selected"] == [] and len(seen["rejected"]) == 1


def test_a_web_link_is_refused_while_dragging(host):
    zone = make(host, extensions=())
    enter(zone, mime(QUrl("https://example.com/ring.png")))
    assert zone._drag == "refuse"
    assert zone.message() == "Only files on this computer or a network drive can be added here."


def test_limit(host, files):
    zone = make(host, max_items=2)
    seen = record(zone)
    drop(zone, mime(files["ring.png"], files["bangle.JPG"], files["pendant.jpg"]))
    assert seen["selected"] == [[files["ring.png"], files["bangle.JPG"]]]
    assert seen["rejected"] == [[files["pendant.jpg"]]]
    assert zone.message() == "Only 2 can be added at a time."


def test_folders(host, files, tmp_path):
    zone = make(host, accept="folders", extensions=())
    seen = record(zone)
    drop(zone, mime(str(tmp_path)))
    drop(zone, mime(files["ring.png"]))
    assert seen["selected"] == [[str(tmp_path)]] and seen["rejected"] == [[files["ring.png"]]]
    assert zone.message() == "Only folders can be added here."


# ---- while dragging ----

def test_drag_that_fits(zone, files):
    event = enter(zone, mime(files["ring.png"]))
    assert event.isAccepted() and zone._drag == "accept"


def test_drag_that_does_not_fit_says_why(zone, files):
    event = enter(zone, mime(files["notes.pdf"]))
    assert event.dropAction() == Qt.DropAction.IgnoreAction and zone._drag == "refuse"
    assert zone.message() == "Only PNG or JPG files can be added here."


def test_a_refusal_does_not_move_the_button(host, files):
    zone = make(host, message="")
    zone.resize(660, 260)  # wide enough for the reason to fit on one line
    zone.layout().activate()
    before = zone.button.geometry()
    enter(zone, mime(files["notes.pdf"]))
    zone.layout().activate()
    QApplication.processEvents()
    assert zone.message() and zone.button.geometry() == before


def test_leaving_puts_everything_back(zone, files):
    enter(zone, mime(files["notes.pdf"]))
    QApplication.sendEvent(zone, QDragLeaveEvent())
    assert zone._drag == "" and zone.message() == "PNG or JPG"


def test_hovering_does_not_touch_the_disk(zone, monkeypatch, tmp_path):
    def boom(_path):
        raise AssertionError("checked the file system during a drag")

    monkeypatch.setattr("os.path.isfile", boom)
    enter(zone, mime(str(tmp_path / "on-a-slow-share.png")))
    assert zone._drag == "accept"


def test_dragged_text_is_not_ours(zone):
    data = QMimeData()
    data.setText("hello")
    enter(zone, data)
    assert zone._drag == ""


def test_disabled_takes_nothing(zone, files):
    seen = record(zone)
    zone.setEnabled(False)
    drop(zone, mime(files["ring.png"]))
    assert seen["selected"] == []


# ---- dialog ----

def test_dialog(zone, files, monkeypatch):
    asked = {}

    def fake(parent, title, directory, filters):
        asked.update(title=title, directory=directory, filters=filters)
        return [files["ring.png"]], ""

    monkeypatch.setattr(QFileDialog, "getOpenFileNames", fake)
    seen = record(zone)
    zone.button.click()
    assert seen["selected"] == [[files["ring.png"]]]
    assert asked["title"] == "Drop photos here" and "*.png *.jpg" in asked["filters"]


def test_cancelling_the_dialog_changes_nothing(zone, monkeypatch):
    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *a: ([], ""))
    seen = record(zone)
    zone.open_dialog()
    assert seen == {"selected": [], "rejected": []} and zone.directory() == ""


def test_one_item_uses_the_single_file_dialog(host, files, monkeypatch):
    zone = make(host, max_items=1)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a: (files["ring.png"], ""))
    seen = record(zone)
    zone.open_dialog()
    assert seen["selected"] == [[files["ring.png"]]]


def test_folder_dialog(host, tmp_path, monkeypatch):
    zone = make(host, accept="folders", extensions=())
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a: str(tmp_path))
    seen = record(zone)
    zone.open_dialog()
    assert seen["selected"] == [[str(tmp_path)]]


def test_the_dialog_reopens_where_it_was(zone, files, tmp_path, monkeypatch):
    opened_in = []

    def fake(parent, title, directory, filters):
        opened_in.append(directory)
        return [files["ring.png"]], ""

    monkeypatch.setattr(QFileDialog, "getOpenFileNames", fake)
    remembered = []
    zone.directory_changed.connect(remembered.append)
    zone.open_dialog()
    zone.open_dialog()
    assert opened_in == ["", str(tmp_path)] and remembered == [str(tmp_path)]


def test_clicking_the_zone_opens_the_dialog(zone, qtbot, monkeypatch):
    calls = []
    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *a: calls.append(1) or ([], ""))
    qtbot.mouseClick(zone, Qt.MouseButton.LeftButton, pos=QPoint(12, 12))
    assert calls == [1]


def test_space_on_the_button_opens_the_dialog(zone, qtbot, monkeypatch):
    calls = []
    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *a: calls.append(1) or ([], ""))
    qtbot.keyClick(zone.button, Qt.Key.Key_Space)
    assert calls == [1]


# ---- clipboard ----

@pytest.fixture
def clipboard(qapp):
    board = QGuiApplication.clipboard()
    yield board
    board.clear()


def test_paste_files(zone, files, clipboard):
    clipboard.setMimeData(mime(files["ring.png"]))
    seen = record(zone)
    assert zone.paste() is True
    assert seen["selected"] == [[files["ring.png"]]]


def test_paste_a_screenshot(zone, clipboard):
    image = QImage(8, 8, QImage.Format.Format_RGB32)
    image.fill(Qt.GlobalColor.red)
    clipboard.setImage(image)
    pasted = []
    zone.image_pasted.connect(pasted.append)
    assert zone.paste() is True
    assert len(pasted) == 1 and pasted[0].size() == image.size()


def test_paste_with_nothing_useful(zone, clipboard):
    clipboard.setText("hello")
    assert zone.paste() is False


# ---- other drop targets ----

def test_a_drop_anywhere_on_the_window(zone, host, files):
    zone.add_drop_target(host)
    seen = record(zone)
    assert enter(host, mime(files["ring.png"])).isAccepted() and zone._drag == "accept"
    drop(host, mime(files["ring.png"]))
    assert seen["selected"] == [[files["ring.png"]]] and zone._drag == ""


def test_without_being_added_the_window_takes_nothing(zone, host, files):
    host.setAcceptDrops(True)
    seen = record(zone)
    drop(host, mime(files["ring.png"]))
    assert seen["selected"] == []


# ---- drawing ----

def pixel(host, zone, x, y):
    return host.grab().toImage().pixelColor(zone.x() + x, zone.y() + y).name()


def test_the_zone_changes_colour_while_a_fitting_drag_is_over_it(zone, host, files):
    before = pixel(host, zone, 40, 40)
    enter(zone, mime(files["ring.png"]))
    assert pixel(host, zone, 40, 40) != before


def test_style(host):
    zone = make(host, style={"background": "#101020"})
    assert pixel(host, zone, 40, 40) != "#ffffff"
    assert "#ffffff" in zone._title.styleSheet().lower()


def test_file_drop_target_without_visible_zone(host, files):
    from vgforma_ui import FileDropTarget

    target = FileDropTarget(host, extensions=(".png",), max_items=1)
    selected, rejected, states = [], [], []
    target.paths_selected.connect(selected.append)
    target.paths_rejected.connect(rejected.append)
    target.drag_changed.connect(states.append)

    enter(host, mime(files["ring.png"]))
    assert target.drag_state() == "accept"
    drop(host, mime(files["ring.png"], files["notes.pdf"]))
    assert selected == [[files["ring.png"]]]
    assert rejected == [[files["notes.pdf"]]]
    assert states == ["accept", ""]
