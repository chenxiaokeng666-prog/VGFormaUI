"""Tests for tones on ProgressBar, Text, Icon (2.3) and QLocale formatting (8.4)."""
from __future__ import annotations

import pytest
from PySide6.QtCore import QLocale

from vgforma_ui import Icon, ProgressBar, Text, ThemeManager
from vgforma_ui.theme.manager import current_theme


def test_progress_bar_tones_and_locale(qapp, qtbot):
    ThemeManager.install(qapp, preset="mist", mode="light")
    bar = ProgressBar(show_text=True, tone="success")
    qtbot.addWidget(bar)
    bar.setLocale(QLocale.c())
    bar.setValue(64)
    bar.resize(260, 24)
    bar.show()

    assert bar.tone() == "success"
    bar.set_tone("warning")
    assert bar.tone() == "warning"

    with pytest.raises(ValueError, match="tone"):
        bar.set_tone("magenta")

    # Fill pixels reflect the warning semantic colour.
    img = bar.grab().toImage()
    expected = current_theme().color("warning").lower()[:7]
    assert any(
        img.pixelColor(x, y).name() == expected
        for x in range(img.width())
        for y in range(img.height())
    )


def test_text_and_icon_tones(qapp, qtbot):
    ThemeManager.install(qapp, preset="mist", mode="light")
    label = Text("Done", tone="success")
    qtbot.addWidget(label)
    label.show()
    expected_ok = current_theme().color("success").lower()[:7]
    assert expected_ok in label.styleSheet().lower()

    label.set_tone("danger")
    expected_err = current_theme().color("danger").lower()[:7]
    assert expected_err in label.styleSheet().lower()

    icon = Icon("warning", tone="warning")
    qtbot.addWidget(icon)
    icon.show()
    assert icon.tone() == "warning"
    icon_img = icon.grab().toImage()
    expected_warn = current_theme().color("warning").lower()[:7]
    assert any(
        icon_img.pixelColor(x, y).name() == expected_warn
        for x in range(icon_img.width())
        for y in range(icon_img.height())
    )
