"""VGForma UI: a component library for Python desktop applications, built on PySide6.

    from vgforma_ui import ThemeManager, Button, TextInput, Card, Row, Column, Page

Pre-release (0.0.x): the API may change between versions.
"""
from vgforma_ui.backdrop import set_window_mica
from vgforma_ui.components._style import set_area_style
from vgforma_ui.components.accent_picker import AccentPicker
from vgforma_ui.components.auto_suggest_box import AutoSuggestBox
from vgforma_ui.components.avatar import Avatar, UserCard
from vgforma_ui.components.badge import Badge
from vgforma_ui.components.breadcrumb_bar import BreadcrumbBar
from vgforma_ui.components.button import Button, ButtonAppearance
from vgforma_ui.components.card import Card, FormField
from vgforma_ui.components.choice import Checkbox, RadioGroup
from vgforma_ui.components.color_picker import ColorPicker
from vgforma_ui.components.combo_box import ComboBox
from vgforma_ui.components.command_bar import CommandBar
from vgforma_ui.components.command_palette import CommandEntry, CommandPalette
from vgforma_ui.components.date_time import Calendar, DatePicker, TimePicker
from vgforma_ui.components.dialog import ConfirmDialog, ContentDialog
from vgforma_ui.components.drawer import Drawer
from vgforma_ui.components.drop_zone import DropZone, FileDropTarget
from vgforma_ui.components.empty_state import EmptyState
from vgforma_ui.components.expander import Expander
from vgforma_ui.components.filter_bar import FilterBar
from vgforma_ui.components.flyout import Flyout
from vgforma_ui.components.hero import HeroSurface
from vgforma_ui.components.icons import ICONS, Icon, IconButton, themed_icon
from vgforma_ui.components.info_bar import InfoBar
from vgforma_ui.components.link_button import LinkButton
from vgforma_ui.components.loading_overlay import LoadingOverlay
from vgforma_ui.components.menu import Menu
from vgforma_ui.components.navigation import NavigationView
from vgforma_ui.components.navigation_rail import NavigationRail
from vgforma_ui.components.number_box import NumberBox
from vgforma_ui.components.pagination import Pagination, Stepper
from vgforma_ui.components.password_input import PasswordInput
from vgforma_ui.components.path_picker import FilePicker, FolderPicker, PathInput
from vgforma_ui.components.progress import ProgressBar
from vgforma_ui.components.progress_ring import ProgressRing
from vgforma_ui.components.scroll_area import ScrollArea
from vgforma_ui.components.search_box import SearchBox
from vgforma_ui.components.segmented import SegmentedControl
from vgforma_ui.components.settings import SettingsCard, SettingsExpander, SettingsRow, SettingsSection
from vgforma_ui.components.skeleton import Skeleton
from vgforma_ui.components.slider import Slider
from vgforma_ui.components.split_pane import SplitPane
from vgforma_ui.components.status_bar import StatusBar, StatusItem
from vgforma_ui.components.switch import Switch
from vgforma_ui.components.tab_view import TabView
from vgforma_ui.components.tag_input import TagInput
from vgforma_ui.components.teaching_tip import TeachingTip
from vgforma_ui.components.text import Separator, Text
from vgforma_ui.components.text_area import TextArea
from vgforma_ui.components.text_input import TextInput
from vgforma_ui.components.title_bar import TitleBar
from vgforma_ui.components.toast import Toast, Toaster
from vgforma_ui.components.tooltip import Tooltip
from vgforma_ui.data._thumbnails import decode_image
from vgforma_ui.data.compare_viewer import CompareViewer
from vgforma_ui.data.data_grid import ColumnDef, DataGrid
from vgforma_ui.data.grid_view import GridItem, TileBadge, VirtualGrid
from vgforma_ui.data.image_viewer import ImageViewer, ViewerItem
from vgforma_ui.data.list_view import LazyListModel, ListItemDelegate, VirtualList
from vgforma_ui.data.property_grid import PropertyGrid, PropertyItem
from vgforma_ui.data.provider import (
    AsyncListProvider,
    CancelToken,
    DetailedListItem,
    ItemBadge,
    ListItem,
    ListProvider,
    PageResult,
    SequenceProvider,
)
from vgforma_ui.data.stat_card import Sparkline, StatCard
from vgforma_ui.data.tree_view import TreeNode, TreeView
from vgforma_ui.i18n import TranslationManager
from vgforma_ui.layouts.boxes import Column, Gap, Page, Row, Spacer
from vgforma_ui.layouts.flow import FlowLayout
from vgforma_ui.layouts.grid import Grid
from vgforma_ui.layouts.responsive import BREAKPOINTS, ResponsiveContainer
from vgforma_ui.taskbar import TaskbarProgress
from vgforma_ui.theme.accents import ACCENTS
from vgforma_ui.theme.manager import ThemeManager, current_theme, on_theme_changed
from vgforma_ui.theme.schema import PRESETS, ThemeError
from vgforma_ui.theme.scope import ThemeScope
from vgforma_ui.theme.tokens import ThemeSnapshot
from vgforma_ui.window_state import WindowState, apply_window_state, bind_window_state, capture_window_state
from vgforma_ui.windows_integration import TrayHelper, send_native_notification, set_window_backdrop

__version__ = "0.1.0a2"

__all__ = [
    "ACCENTS",
    "BREAKPOINTS",
    "ICONS",
    "PRESETS",
    "AccentPicker",
    "AsyncListProvider",
    "AutoSuggestBox",
    "Avatar",
    "Badge",
    "BreadcrumbBar",
    "Button",
    "ButtonAppearance",
    "Calendar",
    "CancelToken",
    "Card",
    "Checkbox",
    "ColorPicker",
    "Column",
    "ColumnDef",
    "ComboBox",
    "CommandBar",
    "CommandEntry",
    "CommandPalette",
    "CompareViewer",
    "ConfirmDialog",
    "ContentDialog",
    "DataGrid",
    "DatePicker",
    "DetailedListItem",
    "Drawer",
    "DropZone",
    "EmptyState",
    "Expander",
    "FileDropTarget",
    "FilePicker",
    "FilterBar",
    "FlowLayout",
    "Flyout",
    "FolderPicker",
    "FormField",
    "Gap",
    "Grid",
    "GridItem",
    "HeroSurface",
    "Icon",
    "IconButton",
    "ImageViewer",
    "InfoBar",
    "ItemBadge",
    "LazyListModel",
    "LinkButton",
    "ListItem",
    "ListItemDelegate",
    "ListProvider",
    "LoadingOverlay",
    "Menu",
    "NavigationRail",
    "NavigationView",
    "NumberBox",
    "Page",
    "PageResult",
    "Pagination",
    "PasswordInput",
    "PathInput",
    "ProgressBar",
    "ProgressRing",
    "PropertyGrid",
    "PropertyItem",
    "RadioGroup",
    "ResponsiveContainer",
    "Row",
    "ScrollArea",
    "SearchBox",
    "SegmentedControl",
    "Separator",
    "SequenceProvider",
    "SettingsCard",
    "SettingsExpander",
    "SettingsRow",
    "SettingsSection",
    "Skeleton",
    "Slider",
    "Spacer",
    "Sparkline",
    "SplitPane",
    "StatCard",
    "StatusBar",
    "StatusItem",
    "Stepper",
    "Switch",
    "TabView",
    "TagInput",
    "TaskbarProgress",
    "TeachingTip",
    "Text",
    "TextArea",
    "TextInput",
    "ThemeError",
    "ThemeManager",
    "ThemeScope",
    "ThemeSnapshot",
    "TileBadge",
    "TimePicker",
    "TitleBar",
    "Toast",
    "Toaster",
    "Tooltip",
    "TranslationManager",
    "TrayHelper",
    "TreeNode",
    "TreeView",
    "UserCard",
    "ViewerItem",
    "VirtualGrid",
    "VirtualList",
    "WindowState",
    "__version__",
    "apply_window_state",
    "bind_window_state",
    "capture_window_state",
    "current_theme",
    "decode_image",
    "on_theme_changed",
    "send_native_notification",
    "set_area_style",
    "set_window_backdrop",
    "set_window_mica",
    "themed_icon",
]
