# Windows verification

Use Python 3.14 and the repository's virtual environment. Install verification tools in that
environment with `.venv\Scripts\python.exe -m pip install -e ".[dev,freeze]"`.
PyInstaller is needed for frozen builds.

## Tests and native screenshots

Run the automated suite and linter from the repository root.

```powershell
.venv\Scripts\python.exe -m pytest
.venv\Scripts\python.exe -m ruff check src tests tools
```

Use the Windows Qt renderer for visual checks. The capture command opens the gallery briefly and
saves its window in light and dark mode for every built-in preset. It verifies that 400, 600 and
700 resolve to distinct Segoe UI faces. Add `--page` for each gallery route under review. The default
routes are Appearance and Icons. Use the automated suite's offscreen backend for behavioral tests.

```powershell
.venv\Scripts\python.exe tools\gallery_demo.py --capture .\dist\source-captures --page progress
```

## PyInstaller one-folder gate

Build on Windows. The command collects packaged theme JSON into the bundle. QtSvg and the
Windows platform plugin are collected through PyInstaller's PySide6 hooks.

```powershell
.venv\Scripts\python.exe -m PyInstaller --onedir --name VGFormaGallery --collect-data vgforma_ui.resources.themes --paths src tools\gallery_demo.py
```

Launch `dist\VGFormaGallery\VGFormaGallery.exe` for the interactive gallery. For the release
gate, run from outside the source tree with Python and Qt plugin path overrides cleared.

```powershell
$galleryExecutable = (Resolve-Path .\dist\VGFormaGallery\VGFormaGallery.exe).Path
$captureDirectory = Join-Path $env:TEMP "VGFormaUI-captures"
Remove-Item Env:\PYTHONPATH, Env:\QT_PLUGIN_PATH, Env:\QT_QPA_PLATFORM_PLUGIN_PATH -ErrorAction SilentlyContinue
Push-Location $env:TEMP
try {
    & $galleryExecutable --capture $captureDirectory --require-frozen
} finally {
    Pop-Location
}
```

The check requires VGForma UI to load from inside the frozen bundle. It switches through all
preset and mode pairs, renders every built-in icon with QtSvg and saves Appearance and Icons
screenshots for inspection. Inspect the captures in both modes. Keep manual Narrator,
high-contrast and mixed-DPI checks separate from this gate.
