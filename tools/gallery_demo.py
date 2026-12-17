"""Windows gallery entry point and visual verification for source or one-folder builds."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from PySide6 import __version__ as pyside_version
from PySide6.QtGui import QFont, QFontInfo, QRawFont
from PySide6.QtWidgets import QApplication

import vgforma_ui
from vgforma_ui import ICONS, PRESETS, Text, ThemeManager, themed_icon
from vgforma_ui.gallery.app import GalleryWindow, main
from vgforma_ui.theme.schema import parse_document

_DEFAULT_PAGES = ("appearance", "icons")


def _verify_fonts() -> None:
    faces = []
    for weight in (QFont.Weight.Normal, QFont.Weight.DemiBold, QFont.Weight.Bold):
        font = QFont("Segoe UI")
        font.setWeight(weight)
        resolved = QFontInfo(font)
        raw = QRawFont.fromFont(font)
        if not raw.isValid() or resolved.family() != "Segoe UI" or resolved.weight() != weight:
            raise RuntimeError(f"Segoe UI {weight.value} resolved to {resolved.family()} {resolved.weight()}")
        faces.append(raw.styleName())
    if len(set(faces)) != len(faces):
        raise RuntimeError(f"Segoe UI resolved to repeated faces: {faces}")
    print(f"Segoe UI faces for 400/600/700: {faces}", flush=True)


def _verify_icons() -> None:
    for name in ICONS:
        image = themed_icon(name).pixmap(24, 24).toImage()
        if image.isNull() or not any(image.pixelColor(x, y).alpha() for y in range(24) for x in range(24)):
            raise RuntimeError(f"Icon {name!r} did not render")


def _capture(
    output: Path, pages: list[str], *, require_frozen: bool, document: dict[str, Any] | None,
) -> None:
    if sys.platform != "win32":
        raise RuntimeError("Visual capture requires Windows")
    if require_frozen:
        root = getattr(sys, "_MEIPASS", None)
        if not getattr(sys, "frozen", False) or not root:
            raise RuntimeError("Expected a frozen gallery")
        if not Path(vgforma_ui.__file__).resolve().is_relative_to(Path(root).resolve()):
            raise RuntimeError(f"VGForma UI loaded outside the bundle: {vgforma_ui.__file__}")

    app = QApplication([sys.argv[0], "-platform", "windows"])
    if app.platformName() != "windows":
        raise RuntimeError(f"Expected the Windows renderer, got {app.platformName()}")
    app.setFont(QFont("Segoe UI", 10))
    _verify_fonts()
    output.mkdir(parents=True, exist_ok=True)
    manager = ThemeManager.install(app, preset=PRESETS[0], mode="light")
    # Screens are grabbed straight after navigation, so animated states must settle at once.
    manager.set_reduced_motion(True)
    window = GalleryWindow(manager)
    window.resize(1100, 820)
    window.show()
    try:
        theme_ids = PRESETS if document is None else (document["id"],)
        for preset in theme_ids:
            if document is None:
                manager.set_preset(preset)
            else:
                manager.load_theme(document)
            for mode in ("light", "dark"):
                manager.set_mode(mode)
                if (manager.snapshot.theme_id, manager.snapshot.mode) != (preset, mode):
                    raise RuntimeError(f"Gallery did not activate {preset} {mode}")
                _verify_icons()
                for page in pages:
                    window.navigation.navigate(page)
                    app.processEvents()
                    headings = [label for label in window.findChildren(Text)
                                if label.isVisible() and label.variant() in {"title", "heading"}]
                    if not headings or not any(QFontInfo(label.font()).weight() >= QFont.Weight.DemiBold
                                               for label in headings):
                        raise RuntimeError(f"No visible semibold heading on {page!r}")
                    path = output / f"{preset}-{mode}-{page}.png"
                    if not window.grab().save(str(path)):
                        raise RuntimeError(f"Could not save {path}")
                print(f"{preset} {mode}: {len(ICONS)} icons rendered, {len(pages)} pages captured", flush=True)
    finally:
        window.close()
    print(f"Python {sys.version.split()[0]}, PySide6 {pyside_version}, Qt platform {app.platformName()}", flush=True)


def run() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path, help="Save gallery images with the Windows renderer.")
    parser.add_argument("--page", action="append", help="Gallery route to capture. Repeat for multiple routes.")
    parser.add_argument("--require-frozen", action="store_true", help="Fail unless executing from the bundle.")
    parser.add_argument("--theme", type=Path, help="Load a theme JSON file into the gallery.")
    args = parser.parse_args()
    document = parse_document(args.theme.read_bytes()) if args.theme is not None else None
    if args.capture is None:
        if args.require_frozen or args.page:
            parser.error("--require-frozen and --page require --capture")
        if document is None:
            return main()
        app = QApplication([sys.argv[0]])
        manager = ThemeManager.install(app, theme=document)
        window = GalleryWindow(manager)
        window.show()
        return app.exec()
    _capture(args.capture, args.page or list(_DEFAULT_PAGES), require_frozen=args.require_frozen, document=document)
    return 0


if __name__ == "__main__":
    sys.exit(run())
