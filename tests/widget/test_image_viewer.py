"""ImageViewer: loading, navigation, zoom and pan."""
import threading

import pytest
import shiboken6
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QImage, QWheelEvent
from PySide6.QtWidgets import QApplication, QLineEdit, QVBoxLayout, QWidget

from vgforma_ui import IconButton, ImageViewer, ThemeManager, ViewerItem, decode_image


class Pictures:
    """A decoder over named sizes. Names in ``held`` wait for release(); unknown names have no picture."""

    def __init__(self, **sizes):
        self.sizes = sizes
        self.calls = []
        self.gates = {}
        self.threads = set()
        self.interruptible = True

    def hold(self, name):
        self.gates[name] = threading.Event()

    def release(self, name=None):
        for key, gate in self.gates.items():
            if name in (None, key):
                gate.set()

    def __call__(self, source, side, cancel):
        self.calls.append((source, side))
        self.threads.add(threading.current_thread())
        gate = self.gates.get(source)
        while gate is not None and not gate.wait(0.005):
            if cancel.cancelled and self.interruptible:
                return None
        if source not in self.sizes:
            return None
        width, height = self.sizes[source]
        image = QImage(width, height, QImage.Format.Format_RGB32)
        image.fill(QColor("#336699"))
        return image


@pytest.fixture
def pictures():
    decoder = Pictures(a=(2000, 1000), b=(800, 1600), c=(1200, 1200), d=(900, 900), e=(900, 900),
                       small=(100, 80), thumb=(200, 100))
    yield decoder
    decoder.release()


@pytest.fixture
def make(qapp, qtbot, pictures):
    ThemeManager.install(qapp, preset="mist", mode="light").set_reduced_motion(True)
    kept = []

    def build(*sources, index=0, **options):
        viewer = ImageViewer(decoder=pictures, **options)
        qtbot.addWidget(viewer)
        kept.append(viewer)
        viewer.resize(800, 600)
        viewer.show()
        QApplication.processEvents()
        if sources:
            viewer.set_items([s if isinstance(s, ViewerItem) else ViewerItem(s, s) for s in sources], index)
        return viewer

    return build


def ready(viewer, qtbot):
    qtbot.waitUntil(lambda: viewer.status() == "ready")
    return viewer


# ---- loading ----

def test_empty(make):
    viewer = make()
    assert viewer.status() == "empty" and viewer.current_index() == -1 and viewer.current_item() is None


def test_loads_the_picture(make, qtbot):
    viewer = ready(make("a"), qtbot)
    assert viewer.picture_size().toTuple() == (2000, 1000)


def test_decodes_off_the_gui_thread(make, qtbot, pictures):
    ready(make("a"), qtbot)
    assert threading.main_thread() not in pictures.threads


def test_loading_until_the_decoder_answers(make, qtbot, pictures):
    pictures.hold("a")
    viewer = make("a")
    assert viewer.status() == "loading"
    pictures.release()
    ready(viewer, qtbot)


def test_preview_shows_while_the_full_picture_loads(make, qtbot, pictures):
    pictures.hold("a")
    viewer = make(ViewerItem("Ring", "a", preview="thumb"))
    qtbot.waitUntil(lambda: viewer.picture_size().toTuple() == (200, 100))
    assert viewer.status() == "loading"
    pictures.release()
    ready(viewer, qtbot)
    assert viewer.picture_size().toTuple() == (2000, 1000)


def test_missing_original_falls_back_to_the_preview(make, qtbot):
    viewer = make(ViewerItem("Ring", "gone", preview="thumb"))
    qtbot.waitUntil(lambda: viewer.status() == "preview")
    assert viewer.picture_size().toTuple() == (200, 100)


def test_neither_picture_nor_preview(make, qtbot):
    viewer = make(ViewerItem("Ring", "gone", preview="also gone"))
    qtbot.waitUntil(lambda: viewer.status() == "failed")


def test_a_decoder_that_raises_is_a_failure(qapp, qtbot):
    def broken(source, side, cancel):
        raise OSError("unplugged")

    viewer = ImageViewer(decoder=broken)
    qtbot.addWidget(viewer)
    viewer.set_items([ViewerItem("Ring", "a")])
    qtbot.waitUntil(lambda: viewer.status() == "failed")


def test_reload_tries_again(make, qtbot, pictures):
    viewer = make("later")
    qtbot.waitUntil(lambda: viewer.status() == "failed")
    pictures.sizes["later"] = (300, 300)
    viewer.reload()
    ready(viewer, qtbot)


def test_neighbours_are_decoded_after_the_current_picture(make, qtbot, pictures):
    pictures.hold("b")
    viewer = make("a", "b", "c", index=1)
    qtbot.wait(100)
    assert {source for source, _ in pictures.calls} == {"b"}
    pictures.release()
    ready(viewer, qtbot)
    qtbot.waitUntil(lambda: {source for source, _ in pictures.calls} == {"a", "b", "c"})


def test_stepping_to_a_decoded_neighbour_is_immediate(make, qtbot, pictures):
    viewer = ready(make("a", "b"), qtbot)
    qtbot.waitUntil(lambda: viewer._loader.cached("b"))
    viewer.next()
    assert viewer.status() == "ready"


def test_stepping_quickly_does_not_decode_everything_passed(make, qtbot, pictures):
    names = [f"p{i}" for i in range(40)]
    pictures.sizes.update({name: (300, 300) for name in names})
    pictures.interruptible = False  # like a real JPEG decode, which runs to the end once started
    for name in names:
        pictures.hold(name)
    viewer = make(*names)
    for _ in range(39):
        viewer.next()
        QApplication.processEvents()
    pictures.release()
    ready(viewer, qtbot)
    assert viewer.current_index() == 39
    assert len({source for source, _ in pictures.calls}) <= 5  # two already running, the last, its neighbour


def test_a_late_result_does_not_replace_the_current_picture(make, qtbot, pictures):
    pictures.hold("a")
    viewer = make("a", "c", "d", "e", "b", cache_mb=0)
    viewer.set_current_index(4)
    ready(viewer, qtbot)
    pictures.release()
    qtbot.wait(120)
    assert viewer.picture_size().toTuple() == (800, 1600)


def test_cache_stays_within_its_budget(make, qtbot):
    viewer = ready(make("a", "b", "c", "d", "e", cache_mb=12), qtbot)
    for index in range(1, 5):
        viewer.set_current_index(index)
        ready(viewer, qtbot)
        assert viewer._loader.cached_bytes() <= 12 * 1024 * 1024


def test_items_are_not_copied(make, qtbot):
    asked = []

    class Lazy:
        def __len__(self):
            return 100_000

        def __getitem__(self, index):
            asked.append(index)
            return ViewerItem(f"Design {index}", "c")

    viewer = make()
    viewer.set_items(Lazy(), 500)
    ready(viewer, qtbot)
    assert set(asked) <= {499, 500, 501}


def test_destroying_the_viewer_stops_its_workers(qapp, qtbot, pictures):
    viewer = ImageViewer(decoder=pictures)  # not given to qtbot, which would close it after it is deleted
    viewer.set_items([ViewerItem("a", "a")])
    ready(viewer, qtbot)
    threads = list(viewer._loader._threads)
    shiboken6.delete(viewer)
    qtbot.waitUntil(lambda: not any(t.is_alive() for t in threads))


def test_the_default_decoder_reads_the_full_size(tmp_path):
    from vgforma_ui import CancelToken

    path = tmp_path / "wide.png"
    QImage(700, 300, QImage.Format.Format_RGB32).save(str(path))
    assert decode_image(str(path), 0, CancelToken()).size().toTuple() == (700, 300)


# ---- navigation ----

def test_next_and_previous(make):
    viewer = make("a", "b", "c")
    seen = []
    viewer.current_changed.connect(seen.append)
    viewer.next()
    viewer.next()
    viewer.next()
    viewer.previous()
    assert seen == [1, 2, 1]


def test_loop(make):
    viewer = make("a", "b", "c", loop=True)
    viewer.previous()
    assert viewer.current_index() == 2
    viewer.next()
    assert viewer.current_index() == 0


def test_buttons_are_disabled_at_the_ends(make):
    viewer = make("a", "b")
    assert not viewer._previous.isEnabled() and viewer._next.isEnabled()
    viewer.next()
    assert viewer._previous.isEnabled() and not viewer._next.isEnabled()


def test_navigation_is_hidden_for_a_single_picture(make):
    viewer = make("a")
    assert not viewer._previous.isVisible() and not viewer._position.isVisible()


def test_index_out_of_range(make):
    viewer = make("a", "b")
    with pytest.raises(IndexError):
        viewer.set_current_index(2)


def test_clearing(make):
    viewer = make("a", "b")
    seen = []
    viewer.current_changed.connect(seen.append)
    viewer.set_items([])
    assert seen == [-1] and viewer.status() == "empty"


# ---- zoom and pan ----

def test_opens_fitted(make, qtbot):
    viewer = ready(make("a"), qtbot)
    canvas = viewer._canvas
    ratio = canvas.devicePixelRatioF()
    assert viewer.is_fitted()
    assert viewer.zoom() == pytest.approx(min(canvas.width() * ratio / 2000, canvas.height() * ratio / 1000))


def test_fit_does_not_enlarge_a_small_picture(make, qtbot):
    viewer = ready(make("small"), qtbot)
    assert viewer.zoom() == 1.0


def test_stays_fitted_when_resized(make, qtbot):
    viewer = ready(make("a"), qtbot)
    before = viewer.zoom()
    viewer.resize(500, 450)
    qtbot.waitUntil(lambda: viewer.zoom() < before)
    assert viewer.is_fitted()


def test_actual_size(make, qtbot):
    viewer = ready(make("a"), qtbot)
    viewer.actual_size()
    assert viewer.zoom() == 1.0 and not viewer.is_fitted()


def test_actual_size_waits_for_the_full_picture(make, qtbot, pictures):
    pictures.hold("a")
    viewer = make(ViewerItem("Ring", "a", preview="thumb"))
    qtbot.waitUntil(lambda: viewer.picture_size().width() == 200)
    assert not viewer._actual.isEnabled()
    pictures.release()
    ready(viewer, qtbot)
    assert viewer._actual.isEnabled()


def test_zoom_limits(make, qtbot):
    viewer = ready(make("a"), qtbot)
    viewer.set_zoom(500)
    assert viewer.zoom() == 16.0
    viewer.set_zoom(0.0001)
    assert viewer.zoom() == pytest.approx(0.02)


def test_zoom_changed(make, qtbot):
    viewer = ready(make("a"), qtbot)
    seen = []
    viewer.zoom_changed.connect(seen.append)
    viewer.set_zoom(2.0)
    assert seen == [2.0]


def test_wheel_keeps_the_point_under_the_cursor(make, qtbot):
    viewer = ready(make("a"), qtbot)
    viewer.actual_size()
    canvas = viewer._canvas
    point = QPointF(canvas.width() * 0.7, canvas.height() * 0.4)
    before = canvas.picture_point(point)
    event = QWheelEvent(point, QPointF(canvas.mapToGlobal(point.toPoint())), QPoint(), QPoint(0, 120),
                        Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False)
    QApplication.sendEvent(canvas, event)
    assert viewer.zoom() == pytest.approx(1.25)
    after = canvas.picture_point(point)
    assert after.x() == pytest.approx(before.x(), abs=0.5) and after.y() == pytest.approx(before.y(), abs=0.5)


def test_drag_pans_and_stops_at_the_edge(make, qtbot):
    viewer = ready(make("a"), qtbot)
    viewer.actual_size()
    canvas = viewer._canvas
    middle = canvas.rect().center()
    start = canvas.picture_point(QPointF(middle))
    qtbot.mousePress(canvas, Qt.MouseButton.LeftButton, pos=middle)
    canvas.pan_by(QPointF(60, 0))
    qtbot.mouseRelease(canvas, Qt.MouseButton.LeftButton, pos=middle)
    assert canvas.picture_point(QPointF(middle)).x() < start.x()
    canvas.pan_by(QPointF(100_000, 100_000))
    corner = canvas.picture_point(QPointF(0, 0))
    assert corner.x() == pytest.approx(0, abs=0.5) and corner.y() == pytest.approx(0, abs=0.5)


def test_a_picture_smaller_than_the_canvas_stays_centred(make, qtbot):
    viewer = ready(make("small"), qtbot)
    canvas = viewer._canvas
    canvas.pan_by(QPointF(300, 300))
    centre = canvas.picture_point(centre_of(canvas))
    assert centre.x() == pytest.approx(50, abs=0.5) and centre.y() == pytest.approx(40, abs=0.5)


def centre_of(widget):
    return QPointF(widget.width() / 2, widget.height() / 2)


def test_double_click_switches_between_fit_and_actual(make, qtbot):
    viewer = ready(make("a"), qtbot)
    qtbot.mouseDClick(viewer._canvas, Qt.MouseButton.LeftButton)
    assert viewer.zoom() == 1.0
    qtbot.mouseDClick(viewer._canvas, Qt.MouseButton.LeftButton)
    assert viewer.is_fitted()


def test_the_next_picture_opens_fitted(make, qtbot):
    viewer = ready(make("a", "b"), qtbot)
    viewer.set_zoom(4)
    viewer.next()
    ready(viewer, qtbot)
    assert viewer.is_fitted()


def test_a_zoom_made_on_the_preview_survives_the_full_picture(make, qtbot, pictures):
    pictures.hold("a")
    viewer = make(ViewerItem("Ring", "a", preview="thumb"))
    qtbot.waitUntil(lambda: viewer.picture_size().width() == 200)
    canvas = viewer._canvas
    viewer.set_zoom(8.0)
    centre = canvas.picture_point(centre_of(canvas))
    pictures.release()
    ready(viewer, qtbot)
    assert not viewer.is_fitted()
    assert viewer.zoom() == pytest.approx(0.8)  # ten times the pixels, the same size on screen
    after = canvas.picture_point(centre_of(canvas))
    assert after.x() == pytest.approx(centre.x() * 10, abs=5) and after.y() == pytest.approx(centre.y() * 10, abs=5)


# ---- keyboard ----

@pytest.fixture
def focused(make, qtbot):
    viewer = ready(make("a", "b", "c", index=1), qtbot)
    viewer.activateWindow()
    viewer.setFocus()
    qtbot.waitUntil(viewer._canvas.hasFocus)
    return viewer


@pytest.mark.parametrize(("key", "index"), [(Qt.Key.Key_Right, 2), (Qt.Key.Key_Left, 0)])
def test_arrow_keys_step(focused, qtbot, key, index):
    qtbot.keyClick(focused._canvas, key)
    assert focused.current_index() == index


def test_zoom_keys(focused, qtbot):
    qtbot.keyClick(focused._canvas, Qt.Key.Key_1)
    assert focused.zoom() == 1.0
    qtbot.keyClick(focused._canvas, Qt.Key.Key_Plus)
    assert focused.zoom() == pytest.approx(1.25)
    qtbot.keyClick(focused._canvas, Qt.Key.Key_Minus)
    assert focused.zoom() == pytest.approx(1.0)
    qtbot.keyClick(focused._canvas, Qt.Key.Key_0)
    assert focused.is_fitted()


@pytest.mark.parametrize("key", [Qt.Key.Key_Escape, Qt.Key.Key_Space])
def test_close_keys(focused, qtbot, key):
    with qtbot.waitSignal(focused.close_requested, timeout=500):
        qtbot.keyClick(focused._canvas, key)


def test_keys_do_nothing_while_typing_beside_the_viewer(qapp, qtbot, pictures):
    window = QWidget()
    qtbot.addWidget(window)
    layout = QVBoxLayout(window)
    viewer = ImageViewer(decoder=pictures)
    field = QLineEdit()
    layout.addWidget(viewer)
    layout.addWidget(field)
    viewer.set_items([ViewerItem(n, n) for n in "abc"], 1)
    window.show()
    window.activateWindow()
    field.setFocus()
    qtbot.waitUntil(field.hasFocus)
    qtbot.keyClicks(field, "10f")
    assert field.text() == "10f" and viewer.current_index() == 1


# ---- text and actions ----

def test_bottom_row(make, qtbot):
    viewer = ready(make(ViewerItem("Ring 1042", "a", caption="Rings")), qtbot)
    assert viewer._title.text() == "Ring 1042"
    assert viewer._info.text() == "2,000 × 1,000 px  ·  Rings"


def test_position(make):
    viewer = make("a", "b", "c", index=2)
    assert viewer._position.text() == "3 of 3"


def test_missing_original_says_so(make, qtbot):
    viewer = make(ViewerItem("Ring", "gone", preview="thumb"))
    qtbot.waitUntil(lambda: viewer.status() == "preview")
    assert viewer._info.text() == "Original not available. Showing the preview."


def test_canvas_is_named_for_screen_readers(make, qtbot):
    viewer = ready(make(ViewerItem("Ring 1042", "a", caption="Rings")), qtbot)
    assert viewer._canvas.accessibleName() == "Ring 1042"
    assert viewer._canvas.accessibleDescription() == "2,000 × 1,000 px  ·  Rings"


def test_app_action(make, qtbot):
    viewer = make("a", "b")
    button = viewer.add_action("folder", "Show in folder", icon="folder")
    assert isinstance(button, IconButton)
    seen = []
    viewer.action_triggered.connect(lambda key, item: seen.append((key, item.source)))
    viewer.next()
    button.click()
    assert seen == [("folder", "b")]


def test_app_actions_are_disabled_with_nothing_to_act_on(make):
    viewer = make()
    button = viewer.add_action("folder", "Show in folder", icon="folder")
    assert not button.isEnabled()
    viewer.set_items([ViewerItem("a", "a")])
    assert button.isEnabled()


def test_duplicate_action_key(make):
    viewer = make()
    viewer.add_action("folder", "Show in folder", icon="folder")
    with pytest.raises(ValueError):
        viewer.add_action("folder", "Again", icon="folder")


# ---- app parts: a widget in the top row, a view of the app's own, keys for the whole window

def test_add_widget_puts_it_in_the_top_row(make, qtbot):
    from vgforma_ui import Button

    viewer = make("a")
    button = Button("Turn in 3D", variant="outline")
    viewer.add_widget(button)
    qtbot.waitUntil(button.isVisible)
    assert viewer.isAncestorOf(button)


def test_a_custom_view_replaces_the_picture(make, qtbot):
    viewer = ready(make("a", "b"), qtbot)
    model = QWidget()
    viewer.set_custom_view(model)
    assert viewer.custom_view() is model and model.isVisible() and not viewer._canvas.isVisible()
    assert not viewer._zoom_in.isEnabled() and not viewer._fit.isEnabled() and not viewer._actual.isEnabled()
    assert viewer._readout.text() == ""
    before = viewer.zoom()
    viewer.zoom_in()
    viewer.actual_size()
    assert viewer.zoom() == before  # zoom keys do nothing to a view that is not the picture
    viewer.set_custom_view(None)
    assert viewer._canvas.isVisible() and viewer._zoom_in.isEnabled() and shiboken6.isValid(model)


def test_the_next_item_goes_back_to_the_picture(make, qtbot):
    viewer = ready(make("a", "b"), qtbot)
    viewer.set_custom_view(QWidget())
    viewer.next()
    assert viewer.custom_view() is None and viewer._canvas.isVisible()


def test_the_same_custom_view_can_be_shown_again(make, qtbot):
    viewer = ready(make("a", "b"), qtbot)
    model = QWidget()
    for _ in range(3):
        viewer.set_custom_view(model)
        viewer.next()
    viewer.set_custom_view(model)
    assert model.isVisible()


def test_window_keys_work_while_focus_is_beside_the_viewer(qapp, qtbot, pictures):
    from vgforma_ui import Button

    window = QWidget()
    qtbot.addWidget(window)
    layout = QVBoxLayout(window)
    viewer = ImageViewer(decoder=pictures, window_keys=True)
    beside = Button("Ring")
    layout.addWidget(viewer)
    layout.addWidget(beside)
    viewer.set_items([ViewerItem(n, n) for n in "abc"], 0)
    window.show()
    window.activateWindow()
    beside.setFocus()
    qtbot.waitUntil(beside.hasFocus)
    qtbot.keyClick(beside, Qt.Key.Key_Right)
    assert viewer.current_index() == 1
    with qtbot.waitSignal(viewer.close_requested, timeout=500):
        qtbot.keyClick(beside, Qt.Key.Key_Escape)


def test_window_keys_leave_typing_alone(qapp, qtbot, pictures):
    window = QWidget()
    qtbot.addWidget(window)
    layout = QVBoxLayout(window)
    viewer = ImageViewer(decoder=pictures, window_keys=True)
    field = QLineEdit()
    layout.addWidget(viewer)
    layout.addWidget(field)
    viewer.set_items([ViewerItem(n, n) for n in "abc"], 1)
    window.show()
    window.activateWindow()
    field.setFocus()
    qtbot.waitUntil(field.hasFocus)
    qtbot.keyClicks(field, "10f")
    qtbot.keyClick(field, Qt.Key.Key_Left)
    assert field.text() == "10f" and field.cursorPosition() == 2 and viewer.current_index() == 1
