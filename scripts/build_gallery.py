"""Build examples/lieflat-gallery.html: every chart type of the lieflat module in both themes.

Specs come from the synthetic demo where the demo has that chart type, otherwise from the example data of the
legacy gallery (plugins/market-research-os/src/mros/render/gallery.py) or a small labelled sample below. Example data only — never evidence.

Usage:  uv run python scripts/build_gallery.py
"""

from __future__ import annotations

import json
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins" / "market-research-os" / "src"))

from mros import brand  # noqa: E402
from mros.console import echo  # noqa: E402
from mros.render import gallery, lieflat  # noqa: E402

OUT = ROOT / "examples" / "lieflat-gallery.html"
NOTE = "пример данных для галереи"
EXTRA = {
    "share": {"type": "share", "title": "Больше трети заявок приходит из поиска",
              "subtitle": "доля заявок по каналам, %", "source_note": NOTE,
              "data": {"parts": [{"label": "Поиск", "value": 37}, {"label": "Реклама", "value": 28},
                                 {"label": "Рекомендации", "value": 21}, {"label": "Соцсети", "value": 14}]}},
    "hundred": {"type": "hundred", "title": "Каждый третий выбирал мастерскую сам",
                "subtitle": "кто принял решение о выборе мастерской, из 100 опрошенных", "source_note": NOTE,
                "data": {"groups": [{"label": "Сам владелец", "value": 34}, {"label": "Знакомые", "value": 38},
                                    {"label": "Отзывы в сети", "value": 16}, {"label": "Мастерская рядом", "value": 12}]}},
}


def demo_specs() -> dict[str, dict]:
    found: dict[str, dict] = {}
    for path in sorted((ROOT / "examples" / "demo-synthetic" / "stages").glob("F*/data/*.json")):
        if path.name.startswith("calc-"):
            continue
        spec = json.loads(path.read_text(encoding="utf-8"))
        if spec.get("type") in lieflat.TYPES and spec["type"] not in found:
            try:
                lieflat.validate(spec)
            except lieflat.ChartSpecError:
                continue
            found[spec["type"]] = spec
    return found


def specs() -> list[tuple[str, dict, str]]:
    demo, legacy = demo_specs(), {kind: normal for kind, normal, _ in gallery.samples()}
    out = []
    for kind in lieflat.TYPES:
        if kind in demo:
            out.append((kind, demo[kind], "демо-исследование"))
        elif kind in legacy:
            out.append((kind, legacy[kind], "пример галереи"))
        else:
            out.append((kind, EXTRA[kind], "пример галереи"))
    return out


def build() -> str:
    rows = []
    for kind, spec, origin in specs():
        cards = []
        for name in ("mindhalla", "forest"):
            t = lieflat.theme(name)
            cards.append(f'<div class="card" style="background:{t["BG"]};color:{t["TXT"]};--mut:{t["MUT"]};'
                         f'--faint:{t["FAINT"]}"><p class="th">{escape(t["label"])}</p>'
                         f'{lieflat.embed(spec, name, f"{kind}-{name}")}</div>')
        rows.append(f'<section id="{kind}"><h2>{kind} <span>· {escape(lieflat.TEMPLATE[kind])} · данные: {origin}'
                    f'</span></h2><div class="pair">{"".join(cards)}</div></section>')
    return ("<!doctype html>\n<html lang=\"ru\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            f"<title>Графики Lieflat — market-research-os</title>\n{brand.meta_html()}\n"
            "<link href=\"https://fonts.googleapis.com/css2?family=Onest:wght@300..800&display=swap\" rel=\"stylesheet\">\n"
            "<style>*{box-sizing:border-box;margin:0}body{font-family:'Onest',system-ui,sans-serif;background:#ECE8E0;"
            "color:#15171A;padding:40px clamp(16px,3vw,40px)}h1{font-weight:500;font-size:clamp(32px,4vw,56px);"
            "letter-spacing:-.04em}p.lead{margin-top:12px;max-width:70ch;color:#5F6166}section{margin-top:40px}"
            "h2{font-size:18px;font-weight:600}h2 span{font-weight:400;color:#5F6166;font-size:14px}"
            ".pair{margin-top:12px;display:grid;grid-template-columns:1fr 1fr;gap:12px}"
            ".card{border-radius:24px;padding:20px;min-width:0;box-shadow:inset 0 0 0 1px rgba(0,0,0,.06)}"
            ".th{font-size:12px;opacity:.7;margin-bottom:10px}footer.brand{margin-top:48px;font-size:13px;color:#5F6166}"
            "@media(max-width:900px){.pair{grid-template-columns:1fr}}"
            f"{lieflat.css()}</style>\n</head>\n<body>\n"
            "<h1>Графики Lieflat</h1><p class=\"lead\">17 типов графиков движка в двух темах. Нажмите на график, "
            "чтобы проиграть его заново. Данные — примеры, не доказательства.</p>\n"
            f"{''.join(rows)}\n{brand.footer_html()}\n{lieflat.script_tag()}\n</body>\n</html>\n")


def main() -> int:
    OUT.write_text(build(), encoding="utf-8")
    echo(f"{OUT.relative_to(ROOT)} · {OUT.stat().st_size // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
