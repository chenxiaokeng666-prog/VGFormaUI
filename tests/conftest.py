import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402

from vgforma_ui.theme.manager import ThemeManager  # noqa: E402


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
