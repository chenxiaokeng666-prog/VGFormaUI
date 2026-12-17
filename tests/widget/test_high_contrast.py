"""The high-contrast preset, and following the operating system's high-contrast mode."""
import pytest

from vgforma_ui import Button, ThemeManager
from vgforma_ui.theme import system_contrast
from vgforma_ui.theme.colors import contrast_ratio
from vgforma_ui.theme.schema import PRESETS
from vgforma_ui.theme.system_contrast import SystemColors, color_roles, mode_of

# The four contrast themes that ship with Windows 11.
AQUATIC = SystemColors("#202020", "#FFFFFF", "#8EE3F0", "#263B50", "#A6A6A6", "#75E9FC")
DESERT = SystemColors("#FFFAEF", "#3D3D3D", "#903909", "#FFF5E3", "#676767", "#1C5E75")
DUSK = SystemColors("#2D3236", "#FFFFFF", "#A1BFDE", "#212D3B", "#A6A6A6", "#70EBDE")
NIGHT_SKY = SystemColors("#000000", "#FFFFFF", "#D6B4FD", "#2B2B2B", "#A6A6A6", "#8080FF")
SYSTEMS = (AQUATIC, DESERT, DUSK, NIGHT_SKY)


@pytest.fixture
def system(monkeypatch):
    """A controllable operating system: set ``colors`` to a SystemColors, or ``active`` without colours."""

    class System:
        active = False
        colors: SystemColors | None = None

        def turn_on(self, colors):
            self.active, self.colors = True, colors

        def turn_off(self):
            self.active, self.colors = False, None

    fake = System()
    monkeypatch.setattr(system_contrast, "is_active", lambda app: fake.active)
    monkeypatch.setattr(system_contrast, "read_colors", lambda app: fake.colors)
    return fake


def test_preset_is_built_in():
    assert "high-contrast" in PRESETS


@pytest.mark.parametrize("mode", ("light", "dark"))
def test_preset_contrast(qapp, mode):
    t = ThemeManager.install(qapp, preset="high-contrast", mode=mode).snapshot
    for background in ("canvas", "surface", "elevated", "selection"):
        assert contrast_ratio(t.color("text"), t.color(background)) >= 7, background
    for role in ("muted_text", "accent", "danger", "warning", "success", "info"):
        assert contrast_ratio(t.color(role), t.color("surface")) >= 7, role
    assert contrast_ratio(t.color("accent_text"), t.color("accent")) >= 7
    assert contrast_ratio(t.color("danger_text"), t.color("danger")) >= 7
    assert contrast_ratio(t.color("border"), t.color("surface")) >= 7
    assert contrast_ratio(t.color("disabled_text"), t.color("disabled_bg")) >= 4.5


def test_choosing_the_preset_is_not_system_high_contrast(qapp, system):
    assert not ThemeManager.install(qapp, preset="high-contrast").snapshot.high_contrast


@pytest.mark.parametrize("colors", SYSTEMS, ids=("aquatic", "desert", "dusk", "night-sky"))
def test_windows_contrast_themes_map_to_readable_roles(colors):
    roles = color_roles(colors)
    for background in ("canvas", "surface", "elevated", "selection"):
        assert contrast_ratio(roles["text"], roles[background]) >= 4.5, background
    assert contrast_ratio(roles["accent"], roles["surface"]) >= 4.5
    assert contrast_ratio(roles["accent_text"], roles["accent"]) >= 4.5
    assert contrast_ratio(roles["danger_text"], roles["danger"]) >= 4.5
    assert roles["border"] == roles["control_border"] == colors.text


def test_selection_is_distinct_from_the_window():
    assert color_roles(NIGHT_SKY)["selection"] != NIGHT_SKY.window


def test_unreadable_highlight_falls_back_to_hot_light_then_text():
    dim = SystemColors("#000000", "#FFFFFF", "#202020", "#FFFFFF", "#A6A6A6", "#75E9FC")
    assert color_roles(dim)["accent"] == "#75E9FC"
    dimmer = SystemColors("#000000", "#FFFFFF", "#202020", "#FFFFFF", "#A6A6A6", "#303030")
    assert color_roles(dimmer)["accent"] == "#FFFFFF"


@pytest.mark.parametrize("colors,mode", ((AQUATIC, "dark"), (DESERT, "light"), (DUSK, "dark"), (NIGHT_SKY, "dark")))
def test_mode_follows_the_window_colour(colors, mode):
    assert mode_of(colors) == mode


def test_install_while_high_contrast_is_on(qapp, system):
    system.turn_on(NIGHT_SKY)
    t = ThemeManager.install(qapp, preset="mist", mode="light").snapshot
    assert t.high_contrast and t.mode == "dark" and t.color("canvas") == "#000000"


def test_on_off_and_on_again(qapp, system):
    manager = ThemeManager.install(qapp, preset="mist", mode="light")
    normal = dict(manager.snapshot.colors)
    system.turn_on(DESERT)
    manager._on_system_contrast()
    assert manager.snapshot.high_contrast and manager.snapshot.color("text") == "#3D3D3D"
    system.turn_off()
    manager._on_system_contrast()
    assert not manager.snapshot.high_contrast and dict(manager.snapshot.colors) == normal
    system.turn_on(AQUATIC)
    manager._on_system_contrast()
    assert manager.snapshot.color("canvas") == "#202020"


def test_switching_between_two_contrast_themes(qapp, system):
    system.turn_on(DESERT)
    manager = ThemeManager.install(qapp)
    system.turn_on(DUSK)
    manager._on_system_contrast()
    assert manager.snapshot.color("canvas") == "#2D3236"


def test_nothing_is_reapplied_when_nothing_changed(qapp, system):
    manager = ThemeManager.install(qapp)
    revision = manager.snapshot.revision
    manager._on_system_contrast()
    assert manager.snapshot.revision == revision


def test_app_theme_changes_wait_until_high_contrast_is_off(qapp, system):
    system.turn_on(NIGHT_SKY)
    manager = ThemeManager.install(qapp, preset="minimal", mode="light")
    manager.set_preset("mist")
    manager.set_accent("rose")
    manager.set_overrides({"color.text": "#123456"})
    assert manager.snapshot.color("text") == "#FFFFFF" and manager.snapshot.color("accent") == "#D6B4FD"
    system.turn_off()
    manager._on_system_contrast()
    assert manager.snapshot.theme_id == "mist"
    assert manager.snapshot.color("text") == "#123456" and manager.snapshot.color("accent") == "#AB3053"


def test_component_colours_are_replaced_and_component_metrics_kept(qapp, system):
    document = {"schema_version": 2, "id": "brand", "extends": "mist",
                "components": {"badge": {"danger": "#FFEEEE", "height": 31}}}
    system.turn_on(NIGHT_SKY)
    badge = ThemeManager.install(qapp, theme=document).snapshot.control("badge")
    assert badge.color("danger") == "#FFFFFF" and badge.metric("height") == 31


def test_layout_metrics_do_not_change(qapp, qtbot, system):
    manager = ThemeManager.install(qapp, preset="mist", mode="light")
    button = Button("Save changes")
    qtbot.addWidget(button)
    button.ensurePolished()
    before = button.sizeHint()
    system.turn_on(NIGHT_SKY)
    manager._on_system_contrast()
    button.ensurePolished()
    assert manager.snapshot.high_contrast and button.sizeHint() == before


def test_opting_out_and_back_in(qapp, system):
    system.turn_on(NIGHT_SKY)
    manager = ThemeManager.install(qapp, preset="mist", mode="light")
    manager.set_follow_system_contrast(False)
    assert not manager.follows_system_contrast and not manager.snapshot.high_contrast
    manager._on_system_contrast()
    assert not manager.snapshot.high_contrast
    manager.set_follow_system_contrast(True)
    assert manager.snapshot.high_contrast


@pytest.mark.parametrize("mode", ("light", "dark"))
def test_without_system_colours_the_preset_is_used(qapp, system, mode):
    system.active = True
    t = ThemeManager.install(qapp, preset="mist", mode=mode).snapshot
    assert t.high_contrast and t.theme_id == "mist"
    assert t.color("text") == ("#000000" if mode == "light" else "#FFFFFF")
