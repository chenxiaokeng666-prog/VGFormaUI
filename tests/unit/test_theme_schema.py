import copy
import json

import pytest

from vgforma_ui.theme.colors import contrast_failures, contrast_ratio, rgba, to_qcolor, to_qss
from vgforma_ui.theme.schema import (
    PRESETS,
    ThemeError,
    load_preset,
    parse_document,
    resolve,
    validate_document,
    validate_overrides,
)
from vgforma_ui.theme.tokens import COLOR_KEYS, METRIC_KEYS


@pytest.mark.parametrize("preset", PRESETS)
@pytest.mark.parametrize("mode", ["light", "dark"])
def test_presets_resolve_completely(preset, mode):
    colors, metrics = resolve(load_preset(preset), mode)
    assert set(colors) == set(COLOR_KEYS)
    for group, keys in METRIC_KEYS.items():
        assert set(metrics[group]) == set(keys)


@pytest.mark.parametrize("preset", PRESETS)
@pytest.mark.parametrize("mode", ["light", "dark"])
def test_presets_meet_contrast_targets(preset, mode):
    colors, _ = resolve(load_preset(preset), mode)
    assert contrast_failures(colors) == []


def test_contrast_ratio_known_values():
    assert contrast_ratio("#000000", "#FFFFFF") == pytest.approx(21.0)
    assert contrast_ratio("#777777", "#777777") == pytest.approx(1.0)


def test_alpha_is_css_order_not_qt_order():
    assert rgba("#11223380") == (0x11, 0x22, 0x33, 0x80)
    q = to_qcolor("#11223380")
    assert (q.red(), q.green(), q.blue(), q.alpha()) == (0x11, 0x22, 0x33, 0x80)
    assert to_qss("#11223380") == "rgba(17, 34, 51, 128)"
    assert to_qss("#112233") == "#112233"


def child(**extra):
    doc = {"schema_version": 1, "id": "brand", "extends": "minimal"}
    doc.update(extra)
    return doc


def test_inheritance_and_alias():
    doc = child(modes={"light": {"color": {"accent": "#123456", "info": "@accent"}}})
    colors, metrics = resolve(doc, "light")
    assert colors["accent"] == "#123456"
    assert colors["info"] == "#123456"
    assert colors["focus"] == "#123456"  # minimal's focus is "@accent", resolved after the override
    assert metrics["radius"]["md"] == 8


@pytest.mark.parametrize(
    ("doc", "path"),
    [
        (child(colour={}), "$.colour"),
        (child(schema_version=3), "$.schema_version"),
        (child(id="Bad Id"), "$.id"),
        (child(modes={"sepia": {}}), "$.modes.sepia"),
        (child(modes={"dark": {"color": {"text": "white"}}}), "$.modes.dark.color.text"),
        (child(modes={"dark": {"color": {"txt": "#FFFFFF"}}}), "$.modes.dark.color.txt"),
        (child(modes={"dark": {"color": {"text": "@nothing"}}}), "$.modes.dark.color.text"),
        (child(metrics={"radius": {"md": -1}}), "$.metrics.radius.md"),
        (child(metrics={"radius": {"md": True}}), "$.metrics.radius.md"),
        (child(metrics={"radius": {"huge": 4}}), "$.metrics.radius.huge"),
        (child(metrics={"shadows": {}}), "$.metrics.shadows"),
    ],
)
def test_invalid_documents_report_json_path(doc, path):
    with pytest.raises(ThemeError) as err:
        validate_document(doc)
    assert err.value.path == path


def test_missing_role_in_standalone_theme():
    doc = copy.deepcopy(load_preset("minimal"))
    doc["id"] = "partial"
    del doc["modes"]["dark"]["color"]["text"]
    with pytest.raises(ThemeError) as err:
        resolve(doc, "dark")
    assert err.value.path == "$.modes.dark.color.text"


def test_alias_cycle_rejected():
    doc = child(modes={"light": {"color": {"info": "@warning", "warning": "@info"}}})
    with pytest.raises(ThemeError, match="alias cycle"):
        resolve(doc, "light")


def test_extends_cycle_rejected():
    docs = {
        "a": {"schema_version": 1, "id": "a", "extends": "b"},
        "b": {"schema_version": 1, "id": "b", "extends": "a"},
    }
    with pytest.raises(ThemeError, match="cycle"):
        resolve(docs["a"], "light", loader=lambda i: docs[i])


def test_unknown_preset():
    with pytest.raises(ThemeError, match="unknown preset"):
        resolve(child(extends="neon"), "light")


def test_parse_document_limits_and_json_errors():
    with pytest.raises(ThemeError, match="invalid JSON"):
        parse_document("{not json")
    with pytest.raises(ThemeError, match="larger than"):
        parse_document(" " * (65 * 1024))
    assert parse_document(json.dumps(child()))["id"] == "brand"


def test_overrides_validation():
    validate_overrides({"color.accent": "#112233", "radius.md": 4, "color.info": "@accent"})
    for bad in ({"color.nope": "#112233"}, {"radius.md": "4"}, {"accent": "#112233"}, {"color.accent": "red"}):
        with pytest.raises(ThemeError):
            validate_overrides(bad)
