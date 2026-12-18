# Themes & Windows Integration

## ThemeManager

`ThemeManager.install(app, preset="mist", mode="system")` manages the application theme:

- **Presets**: `"minimal"`, `"enterprise"`, `"mist"`, `"high-contrast"`
- **Modes**: `"light"`, `"dark"`, `"system"` (automatically tracks Windows dark mode)
- **Live System Accent**: pass `follow_system_accent=True` or call `set_follow_system_accent(True)`
- **High Contrast**: automatically switches to high-contrast colours when Windows High Contrast is enabled
- **Density**: `"compact"`, `"normal"`, `"comfortable"`
- **Per-Window Scopes**: use `ThemeScope(window, preset=..., mode=...)` to theme individual windows independently

## Windows Integration

- `TitleBar(window)`: custom window chrome with Windows 11 Snap Layouts support
- `TaskbarProgress(window)`: wraps `ITaskbarList3` and binds to `ProgressBar`
- `set_window_backdrop(window, "mica" | "acrylic" | "tabbed" | "none")`: Windows 11 DWM backdrop helper
- `WindowState` / `bind_window_state()`: saves and restores window geometry and splitter/pane sizes
- `TrayHelper` / `send_native_notification()`: system tray menu, flyout, and desktop notifications
