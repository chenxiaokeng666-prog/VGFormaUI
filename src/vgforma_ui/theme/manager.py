"""ThemeManager: owns the active theme for one QApplication.

    app = QApplication(sys.argv)
    theme = ThemeManager.install(app, preset="minimal", mode="system")
    theme.set_overrides({"color.accent": "#1D6F63"})

Rules:
- The host owns QApplication. ``install`` never creates one and never replaces the app's QStyle or palette.
- The library's rules are added to the app's style sheet between markers; whatever the host put there is kept.
- While the operating system's high-contrast mode is on, its colours replace the theme's colours. The theme's
  metrics stay, and the theme comes back when the mode goes off. See ``set_follow_system_contrast``.
- Every change is one transaction: validate, resolve, then apply and emit ``theme_changed`` exactly once.
  A bad theme raises :class:`ThemeError` and the previous theme stays active.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from copy import deepcopy
from typing import Any, ClassVar

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import QApplication

from vgforma_ui.styles.qss import build_stylesheet
from vgforma_ui.styles.registry import Recipe, recipe_sheet, validate_name, validate_paths
from vgforma_ui.theme import system_contrast
from vgforma_ui.theme.accents import ACCENTS, accent_colors, accent_colors_for_hex
from vgforma_ui.theme.schema import load_preset, resolve, resolve_all, validate_document, validate_overrides
from vgforma_ui.theme.tokens import Mode, ModeSetting, ThemeSnapshot

BEGIN = "/* vgforma-ui:begin */"
END = "/* vgforma-ui:end */"
_BLOCK = re.compile(re.escape(BEGIN) + r".*?" + re.escape(END) + r"\n?", re.S)


class _ThemeBus(QObject):
    """Process-wide signal components listen to; exists even before a manager is installed."""

    changed = Signal(object)


_bus: _ThemeBus | None = None
_default: ThemeSnapshot | None = None


def theme_bus() -> _ThemeBus:
    global _bus
    if _bus is None:
        _bus = _ThemeBus()
    return _bus


def current_theme() -> ThemeSnapshot:
    """The active snapshot, or the built-in Minimal light theme when no manager is installed."""
    manager = ThemeManager.instance()
    if manager is not None:
        return manager.snapshot
    global _default
    if _default is None:
        colors, metrics = resolve(load_preset("minimal"), "light")
        _default = ThemeSnapshot("minimal", "light", colors, metrics)
    return _default


class _Relay(QObject):
    """Child of the receiver, so Qt deletes it (and PySide drops its connection) together with the receiver."""

    def __init__(self, receiver: QObject, slot: Callable[[ThemeSnapshot], None]) -> None:
        super().__init__(receiver)
        self._slot = slot

    def forward(self, snapshot: ThemeSnapshot) -> None:
        self._slot(snapshot)


def on_theme_changed(receiver: QObject, slot: Callable[[ThemeSnapshot], None]) -> QObject:
    """Call ``slot`` whenever the theme changes, for as long as ``receiver`` exists. Returns the relay object;
    delete it to stop listening early."""
    relay = _Relay(receiver, slot)
    theme_bus().changed.connect(relay.forward)
    return relay


def strip_block(sheet: str) -> str:
    return _BLOCK.sub("", sheet).rstrip()


class ThemeManager(QObject):
    """Active theme for one QApplication. Get it with :meth:`install` or :meth:`instance`."""

    theme_changed = Signal(object)  # ThemeSnapshot

    _instance: ClassVar[ThemeManager | None] = None

    def __init__(self, app: QApplication) -> None:
        super().__init__(app)
        self._app = app
        self._document: dict[str, Any] = load_preset("minimal")
        self._mode: ModeSetting = "system"
        self._overrides: dict[str, object] = {}
        self._density: str | None = None
        self._host_first = True
        self._recipes: dict[str, Recipe] = {}
        self._icons: dict[str, str] = {}
        self._looks: dict[str, dict[str, dict[str, object]]] = {}
        self._building = False
        self._sheet = ""
        self._accent: str | None = None
        self._reduced_motion = False
        self._revision = 0
        self._snapshot: ThemeSnapshot | None = None
        self._system_hooked = False
        self._follow_contrast = True
        self._contrast_hooked = False
        self._contrast_state: object = None
        self._follow_accent = False
        self._accent_hooked = False
        self._system_accent: str | None = None

    # ---- installation -------------------------------------------------------------------------------------------
    @classmethod
    def install(
        cls,
        app: QApplication | None = None,
        *,
        preset: str | None = "minimal",
        theme: Mapping[str, Any] | None = None,
        mode: ModeSetting = "system",
        density: str | None = None,
        host_overrides: bool = False,
        follow_system_accent: bool = False,
    ) -> ThemeManager:
        """Attach to an existing QApplication (or reconfigure the attached manager) and apply the theme."""
        app = app or QApplication.instance()  # type: ignore[assignment]
        if not isinstance(app, QApplication):
            raise RuntimeError("create a QApplication before installing the theme")
        if cls._instance is not None and cls._instance._app is not app:
            cls._instance.uninstall()
        document = dict(theme) if theme is not None else load_preset(preset or "minimal")
        manager = cls._instance or cls(app)
        manager._follow_accent = bool(follow_system_accent)
        try:
            manager._commit(document=document, mode=mode, installing=True, density=density,
                            host_overrides=host_overrides)
        except Exception:
            if cls._instance is not manager:
                manager.deleteLater()
            raise
        return manager

    @classmethod
    def instance(cls) -> ThemeManager | None:
        return cls._instance

    def uninstall(self) -> None:
        """Remove the library's rules from the app's style sheet, keeping the host's own."""
        if self._building:
            raise RuntimeError("recipe builders cannot uninstall the theme")
        self._app.setStyleSheet(strip_block(self._app.styleSheet()))
        self._recipes.clear()
        self._icons.clear()
        self._looks.clear()
        if self._system_hooked:
            self._app.styleHints().colorSchemeChanged.disconnect(self._on_system_scheme)
            self._system_hooked = False
        self._hook_contrast(False)
        self._hook_accent(False)
        if ThemeManager._instance is self:
            ThemeManager._instance = None

    # ---- public API ---------------------------------------------------------------------------------------------
    @property
    def snapshot(self) -> ThemeSnapshot:
        assert self._snapshot is not None
        return self._snapshot

    @property
    def mode_setting(self) -> ModeSetting:
        return self._mode

    @property
    def theme_id(self) -> str:
        return str(self._document["id"])

    def set_preset(self, preset: str) -> None:
        self._commit(document=load_preset(preset))

    def load_theme(self, document: Mapping[str, Any]) -> None:
        """Apply a custom theme document (usually one that ``extends`` a preset)."""
        self._commit(document=dict(document))

    def set_mode(self, mode: ModeSetting) -> None:
        if mode not in ("light", "dark", "system"):
            raise ValueError("mode must be 'light', 'dark' or 'system'")
        self._commit(mode=mode)

    def set_overrides(self, overrides: Mapping[str, object]) -> None:
        """Replace the app-level overrides, e.g. ``{"color.accent": "#1D6F63", "radius.md": 6}``."""
        self._commit(overrides=dict(overrides))

    @property
    def accent(self) -> str | None:
        return self._accent

    def set_accent(self, name: str | None) -> None:
        """Apply a paired light/dark accent. None restores the preset and host overrides."""
        if name is not None and name not in ACCENTS:
            raise ValueError(f"Unknown accent {name!r}")
        if name != self._accent:
            self._commit(accent=name, change_accent=True)

    def register_icon_set(self, namespace: str, paths: Mapping[str, str]) -> None:
        """Register original or licensed 24-unit SVG path data for this manager."""
        if self._building:
            raise RuntimeError("recipe builders cannot register icons")
        icons = validate_paths(namespace, paths)
        if self._icons.keys() & icons.keys():
            raise ValueError("duplicate icon name")
        self._icons.update(icons)

    def icon_path(self, name: str) -> str | None:
        return self._icons.get(name)

    def register_recipe(self, name: str, builder: Recipe, *, replace: bool = False) -> None:
        """Style widgets tagged vgf=app-<name>. Builders return scoped declarations."""
        validate_name(name)
        if name in self._recipes and not replace:
            raise ValueError("duplicate recipe name")
        self._commit(recipes={**self._recipes, name: builder})

    def unregister_recipe(self, name: str) -> None:
        recipes = self._recipes.copy()
        del recipes[name]
        self._commit(recipes=recipes)

    def register_look(self, name: str, styles: Mapping[str, object], *, replace: bool = False) -> None:
        """Name a set of per-component styles, to use as ``look=name`` or with ``set_area_style``.

            theme.register_look("brand", {"Button": {"background": "#7C3AED"}, "Card": {"border": "#7C3AED"}})

        ``replace=True`` changes an existing look, and widgets already using it update.
        """
        from vgforma_ui.components._style import validate_components  # components import this module

        if self._building:
            raise RuntimeError("recipe builders cannot register looks")
        validate_name(name)
        if name in self._looks and not replace:
            raise ValueError("duplicate look name")
        self._looks = {**self._looks, name: validate_components(styles)}
        self._commit()

    def unregister_look(self, name: str) -> None:
        """Remove a look. Widgets using it go back to the theme."""
        looks = self._looks.copy()
        del looks[name]
        self._looks = looks
        self._commit()

    def set_density(self, density: str | None) -> None:
        """Use compact, normal or comfortable. None restores the theme setting."""
        self._commit(density=density, change_density=True)

    def set_reduced_motion(self, reduced: bool) -> None:
        self._commit(reduced_motion=bool(reduced))

    @property
    def follows_system_contrast(self) -> bool:
        return self._follow_contrast

    def set_follow_system_contrast(self, enabled: bool) -> None:
        """Use the operating system's colours while its high-contrast mode is on. On by default."""
        enabled = bool(enabled)
        if enabled == self._follow_contrast:
            return
        self._follow_contrast = enabled
        self._hook_contrast(enabled)
        if self._read_contrast() != self._contrast_state:
            self._commit()

    @property
    def follows_system_accent(self) -> bool:
        return self._follow_accent

    def set_follow_system_accent(self, enabled: bool) -> None:
        """Follow the Windows accent colour when no explicit accent is set."""
        enabled = bool(enabled)
        if enabled == self._follow_accent:
            return
        self._follow_accent = enabled
        self._hook_accent(enabled)
        if self._read_system_accent() != self._system_accent:
            self._commit()

    def _read_system_accent(self) -> str | None:
        return system_contrast.read_system_accent(self._app) if self._follow_accent else None

    def _hook_accent(self, want: bool) -> None:
        if want == self._accent_hooked:
            return
        if want:
            self._app.paletteChanged.connect(self._on_system_accent)
        else:
            self._app.paletteChanged.disconnect(self._on_system_accent)
        self._accent_hooked = want

    def _on_system_accent(self, *_: object) -> None:
        if ThemeManager.instance() is self and self._read_system_accent() != self._system_accent:
            self._commit()

    # ---- internals ----------------------------------------------------------------------------------------------
    def _effective_mode(self, setting: ModeSetting) -> Mode:
        if setting != "system":
            return setting
        scheme = self._app.styleHints().colorScheme()
        return "dark" if scheme == Qt.ColorScheme.Dark else "light"

    def _commit(
        self,
        *,
        document: dict[str, Any] | None = None,
        mode: ModeSetting | None = None,
        overrides: dict[str, object] | None = None,
        reduced_motion: bool | None = None,
        accent: str | None = None,
        change_accent: bool = False,
        installing: bool = False,
        density: str | None = None,
        recipes: dict[str, Recipe] | None = None,
        change_density: bool = False,
        host_overrides: bool = False,
    ) -> None:
        if self._building:
            raise RuntimeError("recipe builders cannot change the theme")
        if mode is not None and mode not in ("light", "dark", "system"):
            raise ValueError("mode must be light, dark or system")
        new_doc = self._document if document is None else deepcopy(document)
        new_mode = self._mode if mode is None else mode
        new_over = self._overrides if overrides is None else overrides
        new_reduced = self._reduced_motion if reduced_motion is None else reduced_motion

        # Validate and resolve everything before touching any state.
        validate_document(new_doc)
        validate_overrides(new_over)
        effective = self._effective_mode(new_mode)
        new_accent = accent if change_accent else self._accent
        resolved_overrides = dict(new_over)
        system_accent = self._read_system_accent() if not new_accent and "color.accent" not in new_over else None
        if new_accent:
            for key, value in accent_colors(new_accent, effective).items():
                resolved_overrides[f"color.{key}"] = value
        elif system_accent:
            for key, value in accent_colors_for_hex(system_accent, effective).items():
                resolved_overrides[f"color.{key}"] = value
        new_density = density if installing or change_density else self._density
        colors, metrics, style, options = resolve_all(new_doc, effective, overrides=resolved_overrides,
                                                     density=new_density)
        contrast = self._read_contrast()
        if contrast is not None:
            # The theme above is still resolved: it is validated, and its metrics and fonts stay in effect.
            if isinstance(contrast, system_contrast.SystemColors):
                effective = system_contrast.mode_of(contrast)
                colors = dict(system_contrast.color_roles(contrast))
            else:
                colors, _ = resolve(load_preset("high-contrast"), effective)
            style = "standard"
            options["components"] = {
                kind: {key: value for key, value in fields.items() if type(value) is int}
                for kind, fields in options.get("components", {}).items()
            }
        snapshot = ThemeSnapshot(str(new_doc["id"]), effective, colors, metrics,
                                 revision=self._revision + 1, reduced_motion=new_reduced,
                                 control_style=style, high_contrast=contrast is not None, **options)
        new_recipes = self._recipes if recipes is None else recipes
        self._building = True
        try:
            sheet = build_stylesheet(snapshot) + recipe_sheet(snapshot, new_recipes)
        finally:
            self._building = False
        self._recipes = new_recipes
        self._sheet = sheet

        self._document, self._mode, self._overrides, self._reduced_motion = new_doc, new_mode, new_over, new_reduced
        self._density = new_density
        if installing:
            self._host_first = not host_overrides
        self._accent = new_accent
        self._system_accent = system_accent
        self._contrast_state = contrast
        self._revision = snapshot.revision
        self._snapshot = snapshot
        # Publish only after validation, before Qt style events or listener callbacks.
        if installing:
            ThemeManager._instance = self
        self._hook_system(new_mode == "system")
        self._hook_contrast(self._follow_contrast)
        self._hook_accent(self._follow_accent)
        self._apply_sheet(sheet)
        self.theme_changed.emit(snapshot)
        theme_bus().changed.emit(snapshot)

    def reapply_stylesheet(self) -> None:
        """Restore VGForma after the host replaces its QSS, without changing theme or revision."""
        if ThemeManager.instance() is not self:
            raise RuntimeError("theme manager is not installed")
        self._apply_sheet(self._sheet)

    def _apply_sheet(self, sheet: str) -> None:
        host = strip_block(self._app.styleSheet())
        block = f"{BEGIN}\n{sheet}{END}\n"
        combined = host + "\n" + block if host and self._host_first else block + host
        if self._app.styleSheet() != combined:
            self._app.setStyleSheet(combined)

    def _hook_system(self, want: bool) -> None:
        hints = self._app.styleHints()
        if want and not self._system_hooked:
            hints.colorSchemeChanged.connect(self._on_system_scheme)
            self._system_hooked = True
        elif not want and self._system_hooked:
            hints.colorSchemeChanged.disconnect(self._on_system_scheme)
            self._system_hooked = False

    def _read_contrast(self) -> object:
        """None when high contrast is off or not followed; otherwise the system colours, or True without them."""
        if not self._follow_contrast or not system_contrast.is_active(self._app):
            return None
        return system_contrast.read_colors(self._app) or True

    def _hook_contrast(self, want: bool) -> None:
        hints = self._app.styleHints()
        accessibility = getattr(hints, "accessibility", None)
        if accessibility is None or want == self._contrast_hooked:
            return
        # Changing between two contrast themes leaves the preference as it is but changes the colour scheme.
        signals = (accessibility().contrastPreferenceChanged, hints.colorSchemeChanged)
        for signal in signals:
            if want:
                signal.connect(self._on_system_contrast)
            else:
                signal.disconnect(self._on_system_contrast)
        self._contrast_hooked = want

    def _on_system_contrast(self, *_: object) -> None:
        if ThemeManager.instance() is self and self._read_contrast() != self._contrast_state:
            self._commit()

    def _on_system_scheme(self, *_: object) -> None:
        if self._mode == "system" and self._effective_mode("system") != self.snapshot.mode:
            self._commit()
