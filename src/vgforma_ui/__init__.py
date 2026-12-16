"""VGForma UI: a component library for Python desktop applications, built on PySide6.

    from vgforma_ui import ThemeManager, Button, TextInput, Card, Row, Column, Page

Pre-release (0.0.x): the API may change between versions.
"""
from vgforma_ui.components.button import Button
from vgforma_ui.components.card import Card, FormField
from vgforma_ui.components.text import Separator, Text
from vgforma_ui.components.text_input import TextInput
from vgforma_ui.data.list_view import LazyListModel, ListItemDelegate, VirtualList
from vgforma_ui.data.provider import ListItem, ListProvider, SequenceProvider
from vgforma_ui.layouts.boxes import Column, Gap, Page, Row, Spacer
from vgforma_ui.theme.manager import ThemeManager, current_theme, on_theme_changed
from vgforma_ui.theme.schema import PRESETS, ThemeError
from vgforma_ui.theme.tokens import ThemeSnapshot

__version__ = "0.0.1"

__all__ = [
    "PRESETS",
    "Button",
    "Card",
    "Column",
    "FormField",
    "Gap",
    "LazyListModel",
    "ListItem",
    "ListItemDelegate",
    "ListProvider",
    "Page",
    "Row",
    "Separator",
    "SequenceProvider",
    "Spacer",
    "Text",
    "TextInput",
    "ThemeError",
    "ThemeManager",
    "ThemeSnapshot",
    "VirtualList",
    "__version__",
    "current_theme",
    "on_theme_changed",
]
