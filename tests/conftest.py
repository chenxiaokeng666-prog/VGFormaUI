import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtCore import QCoreApplication, QEvent  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from vgforma_ui.theme.manager import ThemeManager  # noqa: E402


def _destroy_windows() -> None:
    """Delete what a test left behind. Live widgets are repolished on every later style sheet change."""
    for widget in QApplication.topLevelWidgets():
        if widget.parent() is None:
            widget.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)


@pytest.fixture(autouse=True)
def _fresh_theme(qapp):
    """Each test starts with no manager installed and an empty app style sheet."""
    if ThemeManager.instance() is not None:
        ThemeManager.instance().uninstall()
    qapp.setStyleSheet("")
    yield
    if ThemeManager.instance() is not None:
        ThemeManager.instance().uninstall()
    qapp.setStyleSheet("")
    _destroy_windows()
