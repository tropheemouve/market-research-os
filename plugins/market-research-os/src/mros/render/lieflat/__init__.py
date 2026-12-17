"""Lieflat chart module: chart specs (methodology/schemas/charts/*.schema.json) → SVG drawn in the browser.

The engine embeds a spec next to an empty `<svg data-chart>`; `lieflat.js` renders it on scroll with the page theme.
Ported from Lieflat Charts (PolyForm Noncommercial 1.0.0, see LICENSE in this folder).
"""

from __future__ import annotations

import json
from functools import cache
from html import escape
from pathlib import Path

from ... import schemas

HERE = Path(__file__).resolve().parent
TYPES = ["tam", "tornado", "price_ladder", "strategy_canvas", "perceptual_map", "five_forces", "pestel", "scorecard",
         "evidence_ladder", "van_westendorp", "scenarios", "funnel", "bar", "line", "table_heat", "share", "hundred"]
TEMPLATE = {"tam": "L13 hourglass stream", "funnel": "L13 hourglass stream", "tornado": "F12 dumbbell queue",
            "price_ladder": "F6 paired rungs", "strategy_canvas": "L20 parallel coordinates",
            "perceptual_map": "F8 plumb scatter", "five_forces": "F5 tick rows", "scorecard": "F5 tick rows",
            "evidence_ladder": "F1 rung bars", "bar": "F1 rung bars / F5 tick rows", "line": "F2 hairline line",
            "van_westendorp": "F2 hairline line", "scenarios": "F3 hairline area", "pestel": "L16 matrix heat",
            "table_heat": "L16 matrix heat", "share": "F4 tick donut", "hundred": "L14 hundred field"}
ROLES = ["BG", "TXT", "HERO", "DATA", "DATA2", "FAINTDATA", "MUT", "LAB", "FAINT", "GRID"]
TOTAL_100 = {"share": "parts", "hundred": "groups"}


class ChartSpecError(ValueError):
    pass


@cache
def themes() -> dict:
    return json.loads((HERE / "themes.json").read_text(encoding="utf-8"))


def theme(name: str | None) -> dict:
    return themes().get(name or "mindhalla") or themes()["mindhalla"]


def theme_css(name: str | None) -> str:
    t = theme(name)
    return ":root{" + ";".join(f"--{k.lower()}:{v}" for k, v in t.items() if k.isupper()) + "}"


def validate(spec: dict) -> None:
    kind = spec.get("type")
    if kind not in TYPES:
        raise ChartSpecError(f"unknown chart type {kind!r}")
    errs = schemas.errors(spec, f"charts/{kind}")
    if errs:
        raise ChartSpecError(f"{kind}: {errs[0]}")
    if kind in TOTAL_100:
        total = sum(x["value"] for x in spec["data"][TOTAL_100[kind]])
        if abs(total - 100) > 1:
            raise ChartSpecError(f"{kind}: values must sum to 100 (got {total:g})")


def source_text(spec: dict) -> str:
    parts = []
    if spec.get("source_ids"):
        ids = spec["source_ids"]
        parts.append(", ".join(ids[:8]) + (f" и ещё {len(ids) - 8}" if len(ids) > 8 else ""))
    if spec.get("calc_id"):
        parts.append(f"расчёт {spec['calc_id']}")
    if spec.get("source_note"):
        parts.append(spec["source_note"])
    return ("Источник: " + " · ".join(parts)) if parts else ""


def embed(spec: dict, theme_name: str | None = None, chart_id: str = "chart") -> str:
    """One chart card: an empty svg the script fills, the spec as inline JSON, a caption with title and source."""
    validate(spec)
    payload = json.dumps(spec, ensure_ascii=False).replace("</", "<\\/")
    title, sub = escape(spec["title"]), escape(spec.get("subtitle", ""))
    src = escape(source_text(spec))
    return (f'<figure class="chart" id="{escape(chart_id)}"><figcaption><b>{title}</b>'
            f'{f"<span>{sub}</span>" if sub else ""}</figcaption>'
            f'<div class="scroll"><svg data-chart="{spec["type"]}" data-theme="{escape(theme_name or "mindhalla")}" viewBox="0 0 560 320" '
            f'preserveAspectRatio="xMidYMid meet" role="img" aria-label="{title}"></svg>'
            f'<script type="application/json">{payload}</script></div>'
            f'{f"<p class=src>{src}</p>" if src else ""}</figure>')


def script_tag() -> str:
    """The renderer and both themes, inlined once per page."""
    js = (HERE / "lieflat.js").read_text(encoding="utf-8").replace("</script", "<\\/script")
    data = json.dumps(themes(), ensure_ascii=False)
    return f"<script>window.LIEFLAT_THEMES={data};</script>\n<script>\n{js}\n</script>"


CSS = """
figure.chart{margin:0;display:flex;flex-direction:column;gap:8px;min-width:0}
figure.chart figcaption{display:flex;flex-direction:column;gap:4px}
figure.chart figcaption b{font-size:16px;font-weight:600;letter-spacing:-.01em;line-height:1.25}
figure.chart figcaption span{font-size:13px;color:var(--mut)}
figure.chart svg{width:100%;height:auto;display:block;overflow:visible}
figure.chart svg text{font-family:inherit}
figure.chart .src{font-size:12px;color:var(--faint);line-height:1.45}
.pop{transform-box:fill-box;transform-origin:center;animation:lf-pop .5s cubic-bezier(.2,.7,.3,1.3) both}
@keyframes lf-pop{from{transform:scale(0)}to{transform:none}}
.fade{animation:lf-fade .9s ease both}
@keyframes lf-fade{from{opacity:0}}
.draw{stroke-dasharray:1;stroke-dashoffset:1;animation:lf-draw 1s cubic-bezier(.4,0,.2,1) both}
@keyframes lf-draw{to{stroke-dashoffset:0}}
@media (prefers-reduced-motion:reduce){.pop,.fade{animation:none}.draw{animation:none;stroke-dasharray:none;stroke-dashoffset:0}}
@media (max-width:720px){figure.chart .scroll{overflow-x:auto}figure.chart svg{min-width:520px}}
"""


def css() -> str:
    return CSS
