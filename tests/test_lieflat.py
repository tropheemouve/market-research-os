import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from mros.render import lieflat
from mros.render.gallery import samples

ROOT = Path(__file__).resolve().parents[1]
JS = ROOT / "plugins" / "market-research-os" / "src" / "mros" / "render" / "lieflat" / "lieflat.js"


def _lum(hex_color):
    r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b)]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def test_every_type_has_a_renderer_with_its_template_named():
    text = JS.read_text(encoding="utf-8")
    assert len(lieflat.TYPES) == 17
    for kind in lieflat.TYPES:
        assert re.search(rf"// ════ {kind} · [LF]\d+ [a-z ]+", text), kind
        assert f"R.{kind} = " in text, kind


def test_themes_have_all_roles_and_readable_text():
    for name in ("mindhalla", "forest", "steel"):
        t = lieflat.theme(name)
        assert all(t.get(r, "").startswith("#") for r in lieflat.ROLES), name
        for role in ("TXT", "LAB", "MUT"):
            assert contrast(t[role], t["BG"]) >= 4.5, (name, role, round(contrast(t[role], t["BG"]), 2))


def _spec(kind):
    for k, normal, _ in samples():
        if k == kind:
            return normal
    return None


def test_embed_wraps_svg_and_payload():
    spec = _spec("tam")
    html = lieflat.embed(spec, "forest", "c1")
    assert '<svg data-chart="tam" data-theme="forest"' in html and 'role="img"' in html
    assert f'aria-label="{spec["title"]}"' in html
    payload = re.search(r'<script type="application/json">(.*?)</script>', html, re.S).group(1)
    assert json.loads(payload.replace("<\\/", "</"))["type"] == "tam"


def test_invalid_spec_is_rejected_with_schema_path():
    with pytest.raises(lieflat.ChartSpecError, match="tam"):
        lieflat.embed({"type": "tam", "title": "Плохой", "subtitle": "", "data": {"levels": [{"label": "A"}]}})
    with pytest.raises(lieflat.ChartSpecError, match="sum to 100"):
        lieflat.validate({"type": "share", "title": "Доли не сходятся", "subtitle": "",
                          "data": {"parts": [{"label": "A", "value": 30}, {"label": "B", "value": 30}]}})


def test_script_tag_inlines_once_and_cannot_close_early():
    tag = lieflat.script_tag()
    assert tag.count("<script>") == 2 and "LIEFLAT_THEMES" in tag
    body = tag.split("<script>", 2)[2]
    assert "</script" not in body[:-len("</script>")]


def test_gallery_has_all_types_in_both_themes():
    out = subprocess.run(["uv", "run", "python", str(ROOT / "scripts" / "build_gallery.py")], capture_output=True,
                         text=True, cwd=ROOT)
    assert out.returncode == 0, out.stderr
    html = (ROOT / "examples" / "lieflat-gallery.html").read_text(encoding="utf-8")
    assert len(re.findall(r'<svg data-chart="', html)) == 34 and "<script src" not in html
    assert len(html.encode("utf-8")) < 900 * 1024 and "by Mindhalla" in html


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_js_helpers_format_russian_numbers():
    script = (f"const lf=require({json.dumps(str(JS))});"
              "console.log(JSON.stringify([lf.ru(1234567.5,1), lf.money(3.67e9,'RUB'), lf.money(72e6,'RUB'),"
              " lf.pct(0.355), lf.nice(211.5,200), lf.ru(-12)]))")
    out = subprocess.run(["node", "-e", script], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    got = json.loads(out.stdout)
    assert got[0] == "1 234 567,5" and got[1] == "3,67 млрд ₽" and got[2] == "72 млн ₽"
    assert got[3] == "35,5 %" and got[4] == 2 and got[5] == "−12"
