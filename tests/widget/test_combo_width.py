"""A ComboBox is wide enough for what it paints (4.47)."""
import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QFontMetrics, QIcon, QPixmap
from PySide6.QtWidgets import QApplication, QComboBox, QHBoxLayout, QWidget

from vgforma_ui import ComboBox, ThemeManager
from vgforma_ui.components._styleable import tokens

ITEMS = ["Photos + 3D files", "Photos only", "3D files only"]


def settle():
    for _ in range(4):
        QApplication.processEvents()


@pytest.fixture
def theme(qapp):
    manager = ThemeManager.install(qapp, preset="mist", mode="light")
    manager.set_reduced_motion(True)
    return manager


@pytest.fixture
def make(theme, qtbot):
    hosts = []  # qtbot holds widgets weakly

    def build(items=ITEMS, setup=lambda combo: None):
        host = QWidget()
        qtbot.addWidget(host)
        hosts.append(host)
        row = QHBoxLayout(host)
        combo = ComboBox("Kind", items)
        setup(combo)
        row.addWidget(combo)
        row.addStretch(1)
        host.resize(900, 120)
        host.show()
        settle()
        return combo

    return build


def room(combo):
    """Width left for text by paintEvent: padding before it, a square arrow area after it, and any icon."""
    t = tokens(combo, "combo_box")
    width = combo.width() - t.metric("padding") - t.metric("height")
    if not combo.itemIcon(combo.currentIndex()).isNull():
        width -= combo.iconSize().width() + t.metric("gap")
    return width


def advance(combo, text):
    font = QFont(combo.font())
    font.setPixelSize(tokens(combo, "combo_box").metric("font_size"))
    return QFontMetrics(font).horizontalAdvance(text)


def widest(combo):
    return max(advance(combo, combo.itemText(i)) for i in range(combo.count()))


@pytest.mark.parametrize(("preset", "mode"), [("mist", "light"), ("mist", "dark"), ("high-contrast", "dark")])
def test_fits_when_created_in_a_theme(theme, make, preset, mode):
    theme.set_preset(preset)
    theme.set_mode(mode)
    combo = make()
    assert room(combo) >= widest(combo)


def test_grows_when_the_theme_changes(theme, make):
    combo = make()
    theme.set_preset("high-contrast")
    theme.set_mode("dark")
    settle()
    assert room(combo) >= widest(combo)


def test_returns_to_its_width_when_the_theme_changes_back(theme, make):
    combo = make()
    before = combo.width()
    theme.set_preset("high-contrast")
    settle()
    theme.set_preset("mist")
    theme.set_mode("light")
    settle()
    assert combo.width() == before


def test_follows_a_larger_font(make):
    combo = make()
    before = combo.width()
    combo.set_style_overrides({"font_size": 24})
    settle()
    assert combo.width() > before and room(combo) >= widest(combo)


def test_leaves_room_for_an_icon(make):
    pixmap = QPixmap(16, 16)
    pixmap.fill(Qt.GlobalColor.red)

    def add_icons(combo):
        for index in range(combo.count()):
            combo.setItemIcon(index, QIcon(pixmap))

    combo = make(setup=add_icons)
    assert room(combo) >= widest(combo)


def test_fits_the_placeholder(make):
    def placeholder(combo):
        combo.setPlaceholderText("Choose which files to search")
        combo.setCurrentIndex(-1)

    combo = make(items=["A"], setup=placeholder)
    assert room(combo) >= advance(combo, combo.placeholderText())


def test_minimum_contents_length_still_ignores_long_items(make):
    def short(combo):
        combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        combo.setMinimumContentsLength(6)

    combo = make(items=["x" * 200], setup=short)
    assert combo.sizeHint().width() < 300


def test_default_policy_does_not_resize_for_items_added_after_it_is_shown(make):
    combo = make()
    before = combo.sizeHint().width()
    combo.addItem("A much, much longer option that arrived later")
    settle()
    assert combo.sizeHint().width() == before


def test_adjust_to_contents_does_resize_for_them(make):
    combo = make(setup=lambda c: c.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents))
    combo.addItem("A much, much longer option that arrived later")
    settle()
    assert room(combo) >= widest(combo)
