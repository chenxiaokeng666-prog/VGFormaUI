"""The monospace text role."""
import pytest

from vgforma_ui import Text, ThemeError, ThemeManager


def test_code_text_uses_a_monospace_stack_by_default(qapp, qtbot):
    ThemeManager.install(qapp)
    text = Text("D:/Photos/ring-01.jpg", variant="code")
    qtbot.addWidget(text)
    assert 'font-family: "Cascadia Mono", "Consolas"' in qapp.styleSheet()


def test_theme_can_choose_the_monospace_family(qapp):
    ThemeManager.install(qapp, theme={"schema_version": 2, "id": "mono", "extends": "mist",
                                      "typography": {"mono_family": "JetBrains Mono"}})
    assert 'font-family: "JetBrains Mono"' in qapp.styleSheet()


def test_invalid_monospace_family_is_rejected(qapp):
    with pytest.raises(ThemeError) as error:
        ThemeManager.install(qapp, theme={"schema_version": 2, "id": "mono", "extends": "mist",
                                          "typography": {"mono_family": "x; color: red"}})
    assert error.value.path == "$.typography.mono_family"
