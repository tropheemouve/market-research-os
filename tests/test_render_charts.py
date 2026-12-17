import re
import xml.etree.ElementTree as ET

import pytest

from mros import schemas
from mros.render import build_gallery, charts, gallery

SAMPLES = [(kind, variant, spec) for kind, normal, worst in gallery.samples()
           for variant, spec in (("normal", normal), ("worst", worst))]
BAD = re.compile(r"\b(NaN|None|undefined|Infinity|inf)\b")


@pytest.mark.parametrize("kind,variant,spec", SAMPLES, ids=[f"{k}-{v}" for k, v, _ in SAMPLES])
def test_chart_renders_valid_svg(kind, variant, spec):
    assert schemas.errors(spec, f"charts/{kind}") == []
    svg, table, reason = charts.render(spec)
    assert "<table" in table
    if svg is None:
        assert reason
        return
    root = ET.fromstring(svg)
    width = float(root.get("viewBox").split()[2])
    assert width == charts.W
    for t in root.iter("{http://www.w3.org/2000/svg}text"):
        assert 0 <= float(t.get("x")) <= width, (kind, t.text)
    assert not BAD.search(svg), kind
    assert not BAD.search(table), kind


def test_every_type_is_in_the_gallery():
    assert {k for k, _, _ in SAMPLES} == set(charts.RENDERERS)
    assert len(charts.RENDERERS) >= 15


def test_rendering_is_deterministic():
    assert build_gallery() == build_gallery()


def test_fallback_for_unreadable_shape():
    spec = {"type": "bar", "title": "Слишком много позиций сразу", "subtitle": "", "source_note": "пример",
            "data": {"items": [{"label": f"п{i}", "value": i} for i in range(30)]}}
    svg, table, reason = charts.render(spec)
    assert svg is None and reason and table.count("<tr>") == 31


def test_title_must_be_a_conclusion():
    spec = {"type": "bar", "title": "Цены", "subtitle": "", "source_note": "пример",
            "data": {"items": [{"label": "a", "value": 1}]}}
    assert schemas.errors(spec, "charts/bar")
