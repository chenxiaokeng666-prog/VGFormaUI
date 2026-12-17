import pytest
from PySide6.QtCore import Qt, QVariantAnimation
from PySide6.QtGui import QAccessible
from PySide6.QtWidgets import QApplication, QLineEdit, QPushButton, QVBoxLayout, QWidget
from shiboken6 import isValid

from vgforma_ui import LoadingOverlay, ProgressBar, ThemeManager
from vgforma_ui.gallery.app import GalleryWindow
from vgforma_ui.theme.colors import contrast_ratio
from vgforma_ui.theme.schema import PRESETS


def test_native_progress_values(qapp, qtbot):
    theme = ThemeManager.install(qapp)
    bar = ProgressBar(label="Export progress", show_text=True)
    qtbot.addWidget(bar)
    bar.setRange(0, 80)
    with qtbot.waitSignal(bar.valueChanged) as change:
        bar.setValue(20)
    assert change.args == [20]
    assert bar.text() == "25%"
    accessible = QAccessible.queryAccessibleInterface(bar)
    assert accessible.role() == QAccessible.Role.ProgressBar
    assert accessible.text(QAccessible.Text.Name) == "Export progress"
    assert accessible.valueInterface().currentValue() == 20
    theme.set_mode("dark")
    assert bar.value() == 20


def test_progress_rail_and_value_stay_separate_in_both_directions(qapp, qtbot):
    theme = ThemeManager.install(qapp)
    theme.set_reduced_motion(True)
    bar = ProgressBar(show_text=True, size="md")
    qtbot.addWidget(bar)
    bar.resize(240, 40)
    bar.setValue(50)
    bar.show()
    accent = theme.snapshot.color("accent").lower()
    rail = bar._rail.name()
    image = bar.grab().toImage()
    assert image.pixelColor(60, 20).name() == accent
    assert image.pixelColor(110, 20).name() == rail
    assert image.pixelColor(220, 20).name() != accent

    bar.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    image = bar.grab().toImage()
    assert image.pixelColor(180, 20).name() == accent
    assert image.pixelColor(130, 20).name() == rail
    assert image.pixelColor(20, 20).name() != accent


def test_fill_transition_tracks_native_value_and_respects_reduced_motion(qapp, qtbot):
    theme = ThemeManager.install(qapp)
    bar = ProgressBar()
    qtbot.addWidget(bar)
    bar.setValue(0)
    bar.show()
    bar.setValue(75)
    bar.grab()
    assert bar.value() == 75
    assert bar._fill.state() == QVariantAnimation.State.Running
    theme.set_reduced_motion(True)
    assert bar._fill.state() == QVariantAnimation.State.Stopped
    assert bar._segment() == (0.0, .75)
    bar.reset()
    assert bar._segment() == (0.0, 0.0)


def test_busy_motion_obeys_visibility_theme_and_range(qapp, qtbot):
    theme = ThemeManager.install(qapp)
    bar = ProgressBar()
    qtbot.addWidget(bar)
    bar.setRange(0, 0)
    bar.show()
    qtbot.waitUntil(lambda: bar._motion.state() == QVariantAnimation.State.Running)
    theme.set_reduced_motion(True)
    assert bar._motion.state() == QVariantAnimation.State.Stopped
    assert bar._segment() == (.35, .3)
    theme.set_reduced_motion(False)
    qtbot.waitUntil(lambda: bar._motion.state() == QVariantAnimation.State.Running)
    bar.setRange(0, 100)
    qtbot.waitUntil(lambda: bar._motion.state() == QVariantAnimation.State.Stopped)
    bar.setRange(0, 0)
    qtbot.waitUntil(lambda: bar._motion.state() == QVariantAnimation.State.Running)
    bar.hide()
    assert bar._motion.state() == QVariantAnimation.State.Stopped


@pytest.fixture
def pane(qapp, qtbot):
    theme = ThemeManager.install(qapp)
    window = QWidget()
    qtbot.addWidget(window)
    layout = QVBoxLayout(window)
    field = QLineEdit("keep my input")
    overlay = LoadingOverlay(field, show_delay_ms=0, minimum_visible_ms=0)
    outside = QPushButton("Outside the busy panel")
    layout.addWidget(overlay, 1)
    layout.addWidget(outside)
    window.resize(460, 300)
    window.show()
    window.activateWindow()
    qtbot.waitUntil(window.isActiveWindow)
    field.setFocus()
    qtbot.waitUntil(field.hasFocus)
    yield theme, overlay, field, outside


def test_overlay_tracks_cancellation_and_restores_focus(pane, qtbot):
    theme, overlay, field, outside = pane
    geometry = overlay.geometry()
    overlay.begin("Importing", detail="Step one", cancellable=True)
    assert overlay.is_busy()
    assert not field.isEnabled() and outside.isEnabled()
    assert overlay._cancel.hasFocus()
    assert overlay.geometry() == geometry
    overlay.set_progress(4, maximum=20)
    with pytest.raises(ValueError):
        overlay.set_progress(21, maximum=20)
    assert overlay._bar.value() == 4
    theme.set_mode("dark")
    QApplication.processEvents()
    panel_size = overlay._panel.size()
    with qtbot.waitSignal(overlay.cancel_requested):
        qtbot.keyClick(overlay._cancel, Qt.Key.Key_Escape)
    assert overlay.is_cancelling() and overlay._status.isVisible()
    assert overlay._panel.size() == panel_size
    assert not field.isEnabled()
    with qtbot.assertNotEmitted(overlay.cancel_requested):
        overlay.request_cancel()
        with pytest.raises(RuntimeError):
            overlay.begin("Overlapping job")
    overlay.finish()
    overlay.finish()
    assert not overlay.is_busy() and not overlay.is_cancelling()
    assert field.isEnabled() and field.hasFocus()
    assert field.text() == "keep my input"
    assert overlay.geometry() == geometry


def test_overlay_preserves_external_focus_and_explicit_disable(pane, qtbot):
    _, overlay, field, outside = pane
    field.setEnabled(False)
    outside.setFocus()
    overlay.begin("Searching")
    assert outside.hasFocus()
    with qtbot.assertNotEmitted(overlay.cancel_requested):
        overlay.request_cancel()
    with qtbot.waitSignal(outside.clicked):
        qtbot.keyClick(outside, Qt.Key.Key_Space)
    overlay.finish()
    assert outside.hasFocus()
    assert not field.isEnabled()
    field.setEnabled(True)
    field.setFocus()
    overlay.begin("Searching", cancellable=True)
    outside.setFocus()
    overlay.finish()
    assert outside.hasFocus() and field.isEnabled()


def test_short_panel_scrolls_without_growing_and_destroys_safely(qapp, qtbot):
    ThemeManager.install(qapp)
    overlay = LoadingOverlay(QLineEdit(), show_delay_ms=0, minimum_visible_ms=0)
    overlay.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    overlay.setFixedSize(200, 110)
    overlay.show()
    original_size = overlay.size()
    overlay.begin("Processing a large export", detail="Working through the queued files. " * 5, cancellable=True)
    qtbot.waitUntil(lambda: overlay._scroller.verticalScrollBar().maximum() > 0)
    assert overlay.size() == original_size
    assert overlay._cover.geometry() == overlay.rect()
    assert overlay._scroller.viewport().width() <= overlay.width()
    overlay.deleteLater()
    qtbot.waitUntil(lambda: not isValid(overlay))


@pytest.mark.parametrize("preset", PRESETS)
@pytest.mark.parametrize("mode", ("light", "dark"))
def test_rail_contrast_on_raised_surfaces(qapp, qtbot, preset, mode):
    theme = ThemeManager.install(qapp, preset=preset, mode=mode)
    bar = ProgressBar()
    qtbot.addWidget(bar)
    rail = bar._rail.name()
    assert contrast_ratio(rail, theme.snapshot.color("elevated")) >= 1.5
    assert contrast_ratio(rail, theme.snapshot.color("accent")) >= 3


def test_stacked_bars_reserve_one_value_column(qapp, qtbot):
    theme = ThemeManager.install(qapp, preset="mist", mode="dark")
    theme.set_reduced_motion(True)
    ends = []
    for value in (64, None):
        bar = ProgressBar(show_text=True)
        qtbot.addWidget(bar)
        bar.resize(320, 32)
        if value is None:
            bar.setRange(0, 0)
        else:
            bar.setValue(value)
        bar.show()
        image = bar.grab().toImage()
        ends.append(max(x for x in range(320) if image.pixelColor(x, 16).name() == bar._rail.name()))
    assert ends[0] == ends[1]


def test_delayed_overlay_blocks_input_without_flashing_and_preserves_focus(qapp, qtbot):
    ThemeManager.install(qapp)
    field = QLineEdit()
    overlay = LoadingOverlay(field, show_delay_ms=60, minimum_visible_ms=0)
    qtbot.addWidget(overlay)
    overlay.show()
    overlay.activateWindow()
    qtbot.waitUntil(overlay.isActiveWindow)
    field.setFocus()
    qtbot.waitUntil(field.hasFocus)

    overlay.begin("Quick")
    assert overlay.is_busy() and not field.isEnabled()
    assert overlay.hasFocus() and not overlay._cover.isVisible()
    overlay.finish()
    qtbot.wait(90)
    assert not overlay._cover.isVisible()
    assert field.hasFocus()

    overlay.begin("Slow", cancellable=True)
    qtbot.waitUntil(overlay._cover.isVisible)
    assert overlay._cancel.hasFocus()
    overlay.finish()
    assert field.hasFocus()


def test_minimum_display_time_blocks_until_visible_overlay_can_hide(qapp, qtbot):
    ThemeManager.install(qapp)
    field = QLineEdit()
    overlay = LoadingOverlay(field, show_delay_ms=0, minimum_visible_ms=100)
    qtbot.addWidget(overlay)
    overlay.show()
    overlay.begin("Indexing", cancellable=True)
    overlay.finish()
    # The task is over at once; only the visible panel is held for its minimum.
    assert not overlay.is_busy() and overlay._cover.isVisible()
    assert not field.isEnabled() and not overlay._cancel.isEnabled()
    with qtbot.assertNotEmitted(overlay.cancel_requested):
        overlay.request_cancel()
    qtbot.waitUntil(lambda: not overlay._cover.isVisible())
    assert field.isEnabled()


def test_begin_straight_after_finish_continues_on_the_held_overlay(qapp, qtbot):
    ThemeManager.install(qapp)
    window = QWidget()
    layout = QVBoxLayout(window)
    field = QLineEdit()
    overlay = LoadingOverlay(field, show_delay_ms=0, minimum_visible_ms=100)
    layout.addWidget(overlay)
    qtbot.addWidget(window)
    window.show()
    window.activateWindow()
    qtbot.waitUntil(window.isActiveWindow)
    field.setFocus()
    qtbot.waitUntil(field.hasFocus)

    overlay.begin("Scanning")
    overlay.finish()
    overlay.begin("Indexing", cancellable=True)  # must not raise while the first overlay is held
    assert overlay.is_busy() and overlay._cover.isVisible()
    assert overlay._cancel.isEnabled() and not field.isEnabled()

    qtbot.wait(150)  # past the first task's minimum: the second task keeps the overlay
    assert overlay.is_busy() and overlay._cover.isVisible()
    with qtbot.waitSignal(overlay.cancel_requested):
        overlay.request_cancel()

    overlay.finish()
    qtbot.waitUntil(lambda: not overlay._cover.isVisible())
    # The first task's saved state is restored, not the state the overlay itself imposed.
    assert field.isEnabled()
    qtbot.waitUntil(field.hasFocus)


def test_steps_and_announcements_are_coalesced(qapp, qtbot, monkeypatch):
    ThemeManager.install(qapp)
    overlay = LoadingOverlay(QLineEdit(), show_delay_ms=0, minimum_visible_ms=0)
    qtbot.addWidget(overlay)
    overlay.show()
    spoken = []
    monkeypatch.setattr(overlay, "_announce_now", spoken.append)
    overlay._announce_timer.setInterval(30)
    overlay.begin("Import", steps=("Prepare", "Copy", "Index"), cancellable=True)
    assert spoken == ["Import. Step 1 of 3. Prepare"]
    assert overlay._step_rows[0][2].accessibleName().endswith("Current")
    overlay.set_progress(50)
    overlay.set_step(2, detail="Copying")
    assert overlay._bar.minimum() == overlay._bar.maximum() == 0
    overlay.set_step(3)
    assert overlay._step_rows[0][2].accessibleName().endswith("Completed")
    assert overlay._step_rows[2][2].accessibleName().endswith("Current")
    qtbot.waitUntil(lambda: len(spoken) == 2)
    assert spoken[-1] == "Step 3 of 3. Index"

    overlay.set_message("Wrapping up")
    overlay.request_cancel()
    assert spoken[-1] == "Cancelling…"
    qtbot.wait(60)
    assert len(spoken) == 3
    overlay.finish()
    overlay.begin("Next")
    assert overlay._step_list.isHidden()
    overlay.set_message("Almost there")
    overlay.finish()
    qtbot.wait(60)
    assert spoken[-1] == "Next"


def test_progress_gallery_demo(qapp, qtbot):
    theme = ThemeManager.install(qapp, preset="mist", mode="dark")
    window = GalleryWindow(theme)
    qtbot.addWidget(window)
    window.navigation.navigate("progress")
    window.show()
    overlay = window.findChild(LoadingOverlay)
    start = next(button for button in overlay.findChildren(QPushButton) if button.text() == "Start import")
    qtbot.mouseClick(start, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(overlay.is_busy)
    qtbot.waitUntil(overlay._bar.isVisible)
    qtbot.mouseClick(overlay._cancel, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: not overlay.is_busy())
