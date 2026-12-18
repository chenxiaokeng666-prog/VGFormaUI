"""Extract translatable strings from src/vgforma_ui into a Qt Linguist .ts file.

    .venv\\Scripts\\python tools\\extract_translations.py --out translations\\vgforma_ui_en.ts
"""
from __future__ import annotations

import argparse
import ast
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path


def collect_strings(source_root: Path) -> dict[str, list[tuple[str, str, int]]]:
    """Return ``{context: [(source_text, rel_path, lineno), ...]}`` for all ``tr()`` / ``translate()`` calls."""
    contexts: dict[str, list[tuple[str, str, int]]] = defaultdict(list)
    for py_file in sorted(source_root.rglob("*.py")):
        rel = py_file.relative_to(source_root).as_posix()
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        _visit(tree, rel, None, contexts)
    return dict(contexts)


def _visit(
    node: ast.AST,
    rel: str,
    current_class: str | None,
    contexts: dict[str, list[tuple[str, str, int]]],
) -> None:
    if isinstance(node, ast.ClassDef):
        for child in node.body:
            _visit(child, rel, node.name, contexts)
        return
    if isinstance(node, ast.Call):
        func = node.func
        if (isinstance(func, ast.Attribute) and func.attr == "tr"
                and isinstance(func.value, ast.Name) and func.value.id == "self"
                and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
            contexts[current_class or Path(rel).stem].append((node.args[0].value, rel, node.lineno))
        elif (isinstance(func, ast.Name) and func.id == "tr"
                and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
            contexts[current_class or Path(rel).stem].append((node.args[0].value, rel, node.lineno))
        elif (isinstance(func, ast.Attribute) and func.attr == "translate"
                and len(node.args) >= 2
                and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)
                and isinstance(node.args[1], ast.Constant) and isinstance(node.args[1].value, str)):
            contexts[node.args[0].value].append((node.args[1].value, rel, node.lineno))
    for child in ast.iter_child_nodes(node):
        _visit(child, rel, current_class, contexts)


def build_ts_xml(contexts: dict[str, list[tuple[str, str, int]]], *, language: str = "en") -> str:
    root = ET.Element("TS", version="2.1", language=language)
    for context_name in sorted(contexts):
        ctx_el = ET.SubElement(root, "context")
        name_el = ET.SubElement(ctx_el, "name")
        name_el.text = context_name
        seen: set[str] = set()
        for text, rel, lineno in contexts[context_name]:
            if text in seen:
                continue
            seen.add(text)
            msg = ET.SubElement(ctx_el, "message")
            ET.SubElement(msg, "location", filename=rel, line=str(lineno))
            src = ET.SubElement(msg, "source")
            src.text = text
            tr_el = ET.SubElement(msg, "translation", type="unfinished")
            tr_el.text = ""
    ET.indent(root, space="  ")
    return '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE TS>\n' + ET.tostring(root, encoding="unicode") + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract VGFormaUI strings to a Qt .ts file.")
    parser.add_argument("--src", type=Path, default=Path(__file__).resolve().parents[1] / "src" / "vgforma_ui")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--language", default="en")
    args = parser.parse_args()

    contexts = collect_strings(args.src)
    xml = build_ts_xml(contexts, language=args.language)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(xml, encoding="utf-8")
    total = sum(len({t for t, _, _ in msgs}) for msgs in contexts.values())
    print(f"extracted {total} messages across {len(contexts)} contexts -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
