"""VGForma UI: a component library for Python desktop applications, built on PySide6.

    from vgforma_ui import ThemeManager, Button, TextInput, Card, Row, Column, Page

Pre-release (0.0.x): the API may change between versions.
"""
from vgforma_ui.backdrop import set_window_mica
from vgforma_ui.components._style import set_area_style
from vgforma_ui.components.accent_picker import AccentPicker
from vgforma_ui.components.avatar import Avatar, UserCard
from vgforma_ui.components.badge import Badge
from vgforma_ui.components.button import Button, ButtonAppearance
from vgforma_ui.components.card import Card, FormField
from vgforma_ui.components.choice import Checkbox, RadioGroup
from vgforma_ui.components.combo_box import ComboBox
from vgforma_ui.components.dialog import ConfirmDialog, ContentDialog
from vgforma_ui.components.drop_zone import DropZone
from vgforma_ui.components.empty_state import EmptyState
from vgforma_ui.components.hero import HeroSurface
from vgforma_ui.components.icons import ICONS, Icon, IconButton, themed_icon
from vgforma_ui.components.info_bar import InfoBar
from vgforma_ui.components.link_button import LinkButton
from vgforma_ui.components.loading_overlay import LoadingOverlay
from vgforma_ui.components.menu import Menu
from vgforma_ui.components.navigation import NavigationView
from vgforma_ui.components.navigation_rail import NavigationRail
from vgforma_ui.components.password_input import PasswordInput
from vgforma_ui.components.progress import ProgressBar
from vgforma_ui.components.progress_ring import ProgressRing
from vgforma_ui.components.scroll_area import ScrollArea
from vgforma_ui.components.search_box import SearchBox
from vgforma_ui.components.segmented import SegmentedControl
from vgforma_ui.components.settings import SettingsCard, SettingsExpander, SettingsRow, SettingsSection
from vgforma_ui.components.slider import Slider
from vgforma_ui.components.status_bar import StatusBar, StatusItem
from vgforma_ui.components.switch import Switch
from vgforma_ui.components.text import Separator, Text
from vgforma_ui.components.text_area import TextArea
from vgforma_ui.components.text_input import TextInput
from vgforma_ui.components.title_bar import TitleBar
from vgforma_ui.components.toast import Toast, Toaster
from vgforma_ui.components.tooltip import Tooltip
from vgforma_ui.data._thumbnails import decode_image
from vgforma_ui.data.grid_view import GridItem, TileBadge, VirtualGrid
from vgforma_ui.data.image_viewer import ImageViewer, ViewerItem
from vgforma_ui.data.list_view import LazyListModel, ListItemDelegate, VirtualList
from vgforma_ui.data.provider import (
    AsyncListProvider,
    CancelToken,
    ListItem,
    ListProvider,
    PageResult,
    SequenceProvider,
)
from vgforma_ui.layouts.boxes import Column, Gap, Page, Row, Spacer
from vgforma_ui.theme.accents import ACCENTS
from vgforma_ui.theme.manager import ThemeManager, current_theme, on_theme_changed
from vgforma_ui.theme.schema import PRESETS, ThemeError
from vgforma_ui.theme.tokens import ThemeSnapshot

__version__ = "0.0.1"

__all__ = [
    "ACCENTS",
    "ICONS",
    "PRESETS",
    "AccentPicker",
    "AsyncListProvider",
    "GridItem",
    "ImageViewer",
    "ViewerItem",
    "TileBadge",
    "VirtualGrid",
    "decode_image",
    "Avatar",
    "CancelToken",
    "Badge",
    "Button",
    "ButtonAppearance",
    "Card",
    "Checkbox",
    "Column",
    "ComboBox",
    "ConfirmDialog",
    "ContentDialog",
    "FormField",
    "Gap",
    "DropZone",
    "EmptyState",
    "HeroSurface",
    "Icon",
    "IconButton",
    "InfoBar",
    "LazyListModel",
    "LinkButton",
    "ListItem",
    "ListItemDelegate",
    "ListProvider",
    "LoadingOverlay",
    "Menu",
    "NavigationRail",
    "NavigationView",
    "Page",
    "PageResult",
    "ProgressBar",
    "ProgressRing",
    "RadioGroup",
    "Row",
    "Separator",
    "ScrollArea",
    "SearchBox",
    "SegmentedControl",
    "SequenceProvider",
    "SettingsCard",
    "SettingsExpander",
    "SettingsRow",
    "SettingsSection",
    "Slider",
    "Spacer",
    "StatusBar",
    "StatusItem",
    "Switch",
    "Text",
    "PasswordInput",
    "TextArea",
    "TextInput",
    "ThemeError",
    "ThemeManager",
    "ThemeSnapshot",
    "TitleBar",
    "Toast",
    "Toaster",
    "Tooltip",
    "UserCard",
    "VirtualList",
    "__version__",
    "current_theme",
    "on_theme_changed",
    "set_area_style",
    "set_window_mica",
    "themed_icon",
]
