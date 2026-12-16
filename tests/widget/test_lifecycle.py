import gc

from PySide6.QtCore import SIGNAL, QCoreApplication, QEvent

from vgforma_ui import Button, Card, FormField, Page, Row, Text, TextInput, ThemeManager, VirtualList
from vgforma_ui.theme.manager import theme_bus


def _listeners() -> int:
    return theme_bus().receivers(SIGNAL("changed(PyObject)"))


def _flush() -> None:
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    QCoreApplication.processEvents()
    gc.collect()


def test_100_create_destroy_cycles_leave_no_listeners(qapp):
    theme = ThemeManager.install(qapp, mode="light")
    _flush()
    baseline = _listeners()
    probe = Button("probe")
    assert _listeners() == baseline + 1  # the counter really sees component listeners
    probe.deleteLater()
    _flush()
    for _ in range(100):
        page = Page(Row(Card(Text("t"), header="h"), FormField("f", TextInput()), Button("b"), VirtualList()))
        page.deleteLater()
        _flush()
    assert _listeners() == baseline
    theme.set_mode("dark")  # no callback reaches a deleted widget
