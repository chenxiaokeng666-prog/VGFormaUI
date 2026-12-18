"""Visual regression snapshot capture and diff tool (Windows renderer).

    .venv\\Scripts\\python tools\\visual_regression.py --out build\\snapshots
    .venv\\Scripts\\python tools\\visual_regression.py --baseline build\\snapshots
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PySide6.QtCore import QSize
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

from vgforma_ui import (
    Badge,
    Button,
    Card,
    Checkbox,
    Column,
    ComboBox,
    InfoBar,
    ProgressBar,
    ProgressRing,
    Row,
    SearchBox,
    SegmentedControl,
    Slider,
    Switch,
    Text,
    TextInput,
    ThemeManager,
)

SCENES: tuple[tuple[str, str], ...] = (
    ("mist", "light"),
    ("mist", "dark"),
    ("high-contrast", "dark"),
)


def build_showcase() -> Card:
    """Representative surface combining core controls for visual regression checks."""
    seg = SegmentedControl("Filter")
    seg.add_item("all", "All")
    seg.add_item("photos", "Photos")
    seg.add_item("cad", "3D")
    combo = ComboBox("File type")
    combo.addItems(["All files", "Photos", "3D models"])
    slider = Slider("Min match")
    slider.setValue(60)
    bar = ProgressBar()
    bar.setValue(65)
    ring = ProgressRing()
    ring.setValue(65)
    check = Checkbox("Index subfolders")
    check.setChecked(True)
    switch = Switch("Auto sync")
    switch.setChecked(True)

    card = Card(
        Column(
            Text("Visual Regression Showcase", variant="title"),
            Row(Button("Primary", icon="search"), Button("Secondary", variant="secondary"),
                Badge("Ready", tone="success"), gap=3),
            Row(SearchBox("Search", placeholder="Search designs..."), combo, gap=3),
            Row(TextInput(placeholder="Project name"), seg, gap=3),
            Row(check, switch, slider, gap=4),
            Row(bar, ring, gap=3),
            InfoBar("Synced with library tokens.", tone="info"),
            gap=4,
        ),
        padding=5,
    )
    card.setFixedSize(QSize(760, 420))
    return card


def render_scene(app: QApplication, preset: str, mode: str) -> QImage:
    ThemeManager.install(app, preset=preset, mode=mode)
    widget = build_showcase()
    widget.show()
    app.processEvents()
    image = widget.grab().toImage().convertToFormat(QImage.Format.Format_ARGB32)
    widget.close()
    widget.deleteLater()
    app.processEvents()
    return image


def diff_ratio(first: QImage, second: QImage, *, channel_tolerance: int = 2) -> float:
    """Fraction of pixels differing beyond ``channel_tolerance``."""
    if first.size() != second.size():
        return 1.0
    a = first.convertToFormat(QImage.Format.Format_ARGB32)
    b = second.convertToFormat(QImage.Format.Format_ARGB32)
    w, h = a.width(), a.height()
    total = w * h
    if not total:
        return 0.0
    mismatches = 0
    for y in range(h):
        for x in range(w):
            pa, pb = a.pixelColor(x, y), b.pixelColor(x, y)
            if (abs(pa.red() - pb.red()) > channel_tolerance
                    or abs(pa.green() - pb.green()) > channel_tolerance
                    or abs(pa.blue() - pb.blue()) > channel_tolerance):
                mismatches += 1
    return mismatches / total


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture or compare visual regression snapshots.")
    parser.add_argument("--out", type=Path, help="Directory to write PNG snapshots into.")
    parser.add_argument("--baseline", type=Path, help="Directory of baseline PNGs to compare against.")
    parser.add_argument("--max-diff", type=float, default=0.002, help="Allowed mismatch fraction (default 0.002).")
    args = parser.parse_args()

    app = QApplication.instance() or QApplication([])
    if not isinstance(app, QApplication):
        raise RuntimeError("QApplication required")
    failed = False
    for preset, mode in SCENES:
        name = f"{preset}_{mode}.png"
        image = render_scene(app, preset, mode)
        if args.out is not None:
            args.out.mkdir(parents=True, exist_ok=True)
            image.save(str(args.out / name))
            print(f"wrote {args.out / name}")
        if args.baseline is not None:
            expected = QImage(str(args.baseline / name))
            if expected.isNull():
                print(f"MISSING baseline: {args.baseline / name}")
                failed = True
                continue
            ratio = diff_ratio(expected, image)
            status = "PASS" if ratio <= args.max_diff else "FAIL"
            print(f"{status} {name}: diff={ratio:.6f}")
            if ratio > args.max_diff:
                failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
