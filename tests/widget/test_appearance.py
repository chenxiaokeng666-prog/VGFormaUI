import pytest
from PySide6.QtCore import QStringListModel, Qt
from PySide6.QtWidgets import QWidget

from vgforma_ui import PRESETS, ComboBox, ThemeManager, set_window_mica
from vgforma_ui import backdrop as native
from vgforma_ui.gallery.app import GalleryWindow


@pytest.mark.parametrize("preset", PRESETS)
@pytest.mark.parametrize("mode", ["light", "dark"])
def test_popup_and_keyboard(qapp, qtbot, preset, mode):
    manager = ThemeManager.install(qapp, preset=preset, mode=mode)
    combo = ComboBox("Display", ["Duplicate", "Extend", "First only"])
    qtbot.addWidget(combo)
    combo.setItemData(1, "extend")
    combo.show()
    seen = []
    combo.currentIndexChanged.connect(seen.append)
    qtbot.keyClick(combo, Qt.Key.Key_Down)
    assert combo.currentData() == "extend"
    combo.showPopup()
    qtbot.waitUntil(combo.view().isVisible)
    assert not combo.view().window().grab().isNull()
    qtbot.keyClick(combo.view(), Qt.Key.Key_Down)
    qtbot.keyClick(combo.view(), Qt.Key.Key_Escape)
    assert not combo.view().isVisible()
    assert combo.currentIndex() == 1 and seen == [1]
    manager.set_mode("dark" if mode == "light" else "light")
    assert combo.currentData() == "extend" and seen == [1]
    combo.setEnabled(False)
    combo.grab()


def test_native_model_rtl_and_activation(qtbot):
    with pytest.raises(ValueError):
        ComboBox(" ")
    combo = ComboBox("Layout")
    qtbot.addWidget(combo)
    model = QStringListModel(["A", "B"], combo)
    combo.setModel(model)
    combo.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    combo.show()
    combo.showPopup()
    qtbot.waitUntil(combo.view().isVisible)
    combo.view().window().grab()
    with qtbot.waitSignal(combo.activated) as signal:
        qtbot.mouseClick(combo.view().viewport(), Qt.MouseButton.LeftButton,
                         pos=combo.view().visualRect(model.index(1)).center())
    assert signal.args == [1] and combo.currentText() == "B"


def test_native_backdrop_fallback(qtbot, monkeypatch):
    window = QWidget()
    qtbot.addWidget(window)
    child = QWidget(window)
    with pytest.raises(ValueError):
        set_window_mica(child)
    monkeypatch.setattr(native, "_supported", lambda: False)
    assert not set_window_mica(window)
    monkeypatch.setattr(native, "_supported", lambda: True)

    def failed(*args):
        raise OSError("unsupported")

    monkeypatch.setattr(native, "_set_attributes", failed)
    assert not set_window_mica(window)
    assert window.windowOpacity() == 1


def test_gallery_appearance(qapp, qtbot, monkeypatch):
    monkeypatch.setattr(native, "_supported", lambda: False)
    manager = ThemeManager.install(qapp, preset="mist", mode="light")
    window = GalleryWindow(manager)
    qtbot.addWidget(window)
    window.resize(800, 600)
    window.show()
    assert not window._mica.isEnabled()
    calls = []
    manager.theme_changed.connect(calls.append)
    window._mode.setCurrentText("Dark")
    assert len(calls) == 1 and manager.snapshot.is_dark
    window._preset.setCurrentText("Enterprise")
    assert len(calls) == 2 and manager.theme_id == "enterprise"
    window.grab()
    assert window.stack.currentWidget().horizontalScrollBar().maximum() == 0


def test_popup_theme_and_destruction_cycles(qapp):
    from PySide6.QtCore import QCoreApplication, QEvent

    manager = ThemeManager.install(qapp, preset="mist", mode="light")
    for i in range(30):
        combo = ComboBox("Mode", ["Light", "Dark"])
        combo.show()
        combo.showPopup()
        qapp.processEvents()
        combo.hidePopup()
        manager.set_mode("dark" if i % 2 == 0 else "light")
        combo.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    manager.set_preset("minimal")


def test_inherited_control_style(qapp):
    from vgforma_ui import ThemeError

    manager = ThemeManager.install(qapp, preset="mist", mode="light")
    sheet = qapp.styleSheet()
    selector = 'QPushButton[vgf="button"][vgf_nav="true"]'
    assert selector in sheet
    custom = {"schema_version": 1, "id": "brand", "extends": "mist"}
    manager.load_theme(custom)
    assert manager.theme_id == "brand" and qapp.styleSheet() == sheet
    manager.load_theme(dict(custom, control_style="standard"))
    assert selector not in qapp.styleSheet()
    manager.load_theme(dict(custom, extends="minimal", control_style="subtle"))
    assert selector in qapp.styleSheet()
    before = manager.snapshot
    with pytest.raises(ThemeError) as error:
        manager.load_theme(dict(custom, control_style=True))
    assert error.value.path == "$.control_style" and manager.snapshot is before


@pytest.mark.parametrize("preset", PRESETS)
@pytest.mark.parametrize("mode", ["light", "dark"])
def test_combo_frame_uses_control_edge(qapp, qtbot, mode, preset):
    from vgforma_ui.theme.colors import contrast_ratio

    t = ThemeManager.install(qapp, preset=preset, mode=mode).snapshot
    combo = ComboBox("Mode", ["One"])
    qtbot.addWidget(combo)
    combo.resize(200, t.control_height())
    image = combo.grab().toImage()
    edge = image.pixelColor(0, image.height() // 2).name()
    assert edge == t.color("control_border").lower()
    assert contrast_ratio(edge, t.color("surface")) >= 3


def test_external_theme_changes_sync_gallery(qapp, qtbot, monkeypatch):
    manager = ThemeManager.install(qapp, mode="light")
    window = GalleryWindow(manager)
    qtbot.addWidget(window)
    events = []
    manager.theme_changed.connect(events.append)
    manager.set_mode("dark")
    selectors = (window._mode, window._sidebar_mode)
    assert all(c.currentText() == "Dark" for c in selectors)
    manager.load_theme({"id": "brand", "extends": "mist", "schema_version": 1})
    assert all(c.currentIndex() == -1 for c in (window._preset, window._sidebar_preset))
    monkeypatch.setattr(manager, "_effective_mode", lambda mode: "light")
    manager.set_mode("system")
    assert all(c.currentText() == "System (Light)" for c in selectors)
    monkeypatch.setattr(manager, "_effective_mode", lambda mode: "dark")
    manager._on_system_scheme()
    assert all(c.currentText() == "System (Dark)" for c in selectors)
    assert manager.mode_setting == "system" and len(events) == 4
