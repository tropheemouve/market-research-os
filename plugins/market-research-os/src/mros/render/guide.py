"""«Как устроено исследование»: docs/how-it-works.md and docs/how-it-works.html built from the registry."""

from __future__ import annotations

from html import escape
from pathlib import Path

from .. import brand, registry
from ..paths import project_root

INTRO_RU = [
    "Исследование идёт по девяти этапам: от вопроса, который нужно решить, до решения «запускать, менять курс "
    "или остановиться». Агенты делают всё, что можно сделать за столом: ищут источники, сохраняют цитаты, "
    "считают, пишут отчёт и проверяют друг друга.",
    "Между этапами стоят контрольные точки. На каждой движок сравнивает результат с порогами, которые вы "
    "утвердили на первом этапе, и решает, можно ли идти дальше без вас.",
    "Если результат на грани, следующий этап требует живых людей или пора принимать финальное решение, движок "
    "останавливается, обновляет отчёт index.html и говорит, что нужно от вас.",
]

# Mindhalla theme: warm paper, graphite ink, one terracotta accent (shared with the artifact and lieflat themes).
TOKENS = {"bg": "#F7F5F0", "card": "#FFFFFF", "ink": "#15171A", "ink2": "#2E3136", "mut": "#5F6166",
          "line": "#E6E2DA", "accent": "#B4482F", "accent2": "#E39A80", "pale": "#F3E3DC"}

ICONS = {  # 24×24 line icons, stroke = currentColor
    "question": '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .8-1 1.5V14"/>'
                '<circle cx="12" cy="17.2" r=".6" fill="currentColor"/>',
    "desk": '<rect x="4" y="4" width="16" height="12" rx="1.5"/><path d="M8 20h8M12 16v4M7.5 8h9M7.5 11.5h6"/>',
    "talk": '<path d="M4 6.5A2.5 2.5 0 0 1 6.5 4h7A2.5 2.5 0 0 1 16 6.5v4a2.5 2.5 0 0 1-2.5 2.5H9l-3 3v-3H6.5'
            'A2.5 2.5 0 0 1 4 10.5z"/><path d="M18 9h.5A1.5 1.5 0 0 1 20 10.5V14a1.5 1.5 0 0 1-1.5 1.5H18v2.5'
            'l-2.5-2.5H12"/>',
    "count": '<path d="M5 19V11M10 19V6M15 19v-5M20 19V9"/>',
    "idea": '<path d="M9 17h6M10 20h4M12 3a6 6 0 0 0-3.5 10.9c.4.3.5.7.5 1.1v.5h6V15c0-.4.1-.8.5-1.1A6 6 0 0 0 12 3z"/>',
    "test": '<path d="M9 3h6M10 3v6l-5 9a1.5 1.5 0 0 0 1.3 2.2h11.4A1.5 1.5 0 0 0 19 18l-5-9V3"/><path d="M7.5 14h9"/>',
    "price": '<path d="M3 12V4h8l9 9-8 8z"/><circle cx="7.5" cy="8.5" r="1.3"/>',
    "money": '<rect x="3" y="6" width="18" height="12" rx="1.5"/><circle cx="12" cy="12" r="2.6"/>'
             '<path d="M6 9.5v5M18 9.5v5"/>',
    "decision": '<path d="M12 3v6M12 9l-6 6M12 9l6 6"/><circle cx="6" cy="18" r="2.2"/><circle cx="18" cy="18" r="2.2"/>',
}


def icon_svg(name: str, size: int = 22) -> str:
    return (f'<svg class="ic" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            f"{ICONS.get(name, ICONS['question'])}</svg>")


def build_md(items: list[dict]) -> str:
    out = ["# Как устроено исследование", "", "Сделано в market-research-os by Mindhalla.", ""]
    for para in INTRO_RU:
        out += [para, ""]
    out += ["| № | Этап | Что происходит | Контрольная точка |", "|---|---|---|---|"]
    for n, it in enumerate(items, 1):
        out.append(f"| {n} | {it['public_name_ru']} ({it['id']}) | {it['tagline_ru']} | {it['gate']['question_ru']} |")
    out.append("")
    for n, it in enumerate(items, 1):
        out += [f"## {it['public_name_ru']}", "",
                f"*Этап {n} из 9 · {it['id']} · {it['duration_ru']}.* {it['tagline_ru']}.", "",
                it["about_ru"], "", "**Зачем.** " + it["benefit_ru"], "", "**Что получите.**", ""]
        out += [f"- {d}" for d in it["deliverables_ru"]]
        out += ["", "**Практики.**", ""]
        out += [f"- **{p['name']}** — {p['what_ru']}" for p in it["practices"]]
        out += ["", "**Что делаете вы.** " + it["human_ru"], "",
                f"**{it['gate']['public_name_ru']}:** {it['gate']['question_ru']}", ""]
    return "\n".join(out)


CSS = """
:root{--bg:%(bg)s;--card:%(card)s;--ink:%(ink)s;--ink2:%(ink2)s;--mut:%(mut)s;--line:%(line)s;--accent:%(accent)s;
--accent2:%(accent2)s;--pale:%(pale)s}
*{box-sizing:border-box;margin:0;padding:0}
html{background:var(--bg);scroll-behavior:smooth;scroll-padding-top:24px}
p,li{text-wrap:pretty}
:focus-visible{outline:2px solid var(--accent);outline-offset:4px;border-radius:4px}
body{background:var(--bg);color:var(--ink);font-family:'Onest',system-ui,sans-serif;-webkit-font-smoothing:antialiased;
line-height:1.5}
.wrap{max-width:1200px;margin:0 auto;padding:0 clamp(16px,3.4vw,40px)}
header.top{padding-top:clamp(40px,6vw,88px);padding-bottom:clamp(28px,4vw,48px)}
.kick{font-size:14px;color:var(--mut)}
h1{margin-top:28px;font-weight:500;font-size:clamp(38px,5.6vw,80px);line-height:1;letter-spacing:-.045em;text-wrap:balance}
h1 em{font-style:normal;color:var(--accent)}
.intro{margin-top:28px;display:grid;grid-template-columns:repeat(3,1fr);gap:24px;max-width:1100px}
.intro p{font-size:16px;color:var(--ink2)}
.rail{margin:clamp(32px,4vw,56px) 0 0;display:grid;grid-template-columns:repeat(auto-fit,minmax(108px,1fr));gap:20px 8px}
.rail a{display:flex;flex-direction:column;gap:6px;text-decoration:none;color:var(--ink);
border-top:3px solid var(--accent);padding:10px 4px 6px 0}
.rail a:hover b{text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:.18em}
.rail a span{font-size:13px;color:var(--mut)}
.rail a b{font-size:14px;font-weight:500;line-height:1.2}
.stages{margin-top:clamp(40px,5vw,72px);margin-bottom:clamp(40px,5vw,72px);display:flex;flex-direction:column;gap:0}
.stage{background:var(--card);border-radius:24px;box-shadow:0 0 0 1px rgb(0 0 0/.05),0 1px 2px -1px rgb(0 0 0/.06),0 2px 6px rgb(0 0 0/.04);scroll-margin-top:24px;padding:clamp(20px,2.6vw,36px);
display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:clamp(20px,3vw,48px)}
.stage .head{display:flex;flex-direction:column;gap:14px}
.stage .no{display:flex;align-items:center;gap:12px;color:var(--accent);font-size:14px;font-weight:600}
.stage .no .ic{color:var(--accent)}
.stage h2{font-size:clamp(28px,2.8vw,42px);font-weight:500;letter-spacing:-.035em;line-height:1.05;text-wrap:balance}
.stage .tag{font-size:17px;color:var(--ink2)}
.stage .about{font-size:15px;color:var(--ink2)}
.stage .benefit{font-size:15px;background:var(--pale);border-radius:14px;padding:14px 18px}
.stage h3{font-size:15px;font-weight:600;margin-bottom:8px}
.stage ul{list-style:none;display:flex;flex-direction:column;gap:6px}
.stage li{font-size:15px;color:var(--ink2);padding-left:16px;position:relative}
.stage li::before{content:'';position:absolute;left:0;top:.62em;width:6px;height:6px;border-radius:50%;
background:var(--accent2)}
.stage li b{font-weight:600;color:var(--ink)}
.stage .side{display:flex;flex-direction:column;gap:20px}
.stage .you{font-size:15px}
.gate{display:flex;align-items:center;gap:14px;padding:16px clamp(20px,2.6vw,36px);color:var(--ink2);font-size:15px}
.gate .dot{flex:0 0 auto;width:28px;height:28px;border-radius:50%;border:2px solid var(--accent);display:grid;
place-items:center;font-size:12px;font-weight:700;color:var(--accent);background:var(--bg)}
.gate b{font-weight:600}
footer.brand{border-top:1px solid var(--line);padding:28px 0 48px;font-size:13px;color:var(--mut)}
@media(max-width:860px){.intro{grid-template-columns:1fr;gap:14px}.stage{grid-template-columns:1fr}}
@media(max-width:560px){.rail{grid-template-columns:1fr;gap:0}.rail a{flex-direction:row;align-items:center;gap:12px;min-height:44px;
border-top:0;border-left:3px solid var(--accent);padding:6px 0 6px 14px}.rail a span{flex:0 0 52px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
@media print{.rail{display:none}.stage{break-inside:avoid}}
"""


def css(tokens: dict | None = None) -> str:
    out = CSS
    for key, value in (tokens or TOKENS).items():
        out = out.replace(f"%({key})s", value)
    return out


def build_html(items: list[dict]) -> str:
    rail = "".join(f'<a href="#{it["id"].lower()}"><span>Этап {n}</span><b>{escape(it["public_name_ru"])}</b></a>'
                   for n, it in enumerate(items, 1))
    blocks = []
    for n, it in enumerate(items, 1):
        deliv = "".join(f"<li>{escape(d)}</li>" for d in it["deliverables_ru"])
        prac = "".join(f"<li><b>{escape(p['name'])}</b> — {escape(p['what_ru'])}</li>" for p in it["practices"])
        blocks.append(
            f'<section class="stage" id="{it["id"].lower()}"><div class="head">'
            f'<div class="no">{icon_svg(it["icon"])}Этап {n} из 9 · {escape(it["duration_ru"])}</div>'
            f'<h2>{escape(it["public_name_ru"])}</h2><p class="tag">{escape(it["tagline_ru"])}</p>'
            f'<p class="about">{escape(it["about_ru"])}</p><p class="benefit"><b>Зачем.</b> {escape(it["benefit_ru"])}</p>'
            f'<p class="you"><b>Что делаете вы.</b> {escape(it["human_ru"])}</p>'
            f'</div><div class="side"><div><h3>Что получите</h3><ul>{deliv}</ul></div>'
            f'<div><h3>Практики</h3><ul>{prac}</ul></div></div></section>'
            f'<div class="gate" data-gate="{it["gate"]["id"]}"><span class="dot">{n - 1}</span>'
            f'<span><b>{escape(it["gate"]["public_name_ru"])}.</b> {escape(it["gate"]["question_ru"])}</span></div>')
    intro = "".join(f"<p>{escape(p)}</p>" for p in INTRO_RU)
    return ("<!doctype html>\n<html lang=\"ru\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            f"<title>Как устроено исследование — market-research-os</title>\n{brand.meta_html()}\n"
            "<link rel=\"preconnect\" href=\"https://fonts.googleapis.com\">\n"
            "<link href=\"https://fonts.googleapis.com/css2?family=Onest:wght@300..800&display=swap\" "
            "rel=\"stylesheet\">\n"
            f"<style>{css()}</style>\n</head>\n<body>\n"
            f'<header class="top wrap"><p class="kick">market-research-os · by {brand.NAME}</p>'
            f"<h1>Как устроено<br><em>исследование.</em></h1><div class=\"intro\">{intro}</div>"
            f'<nav class="rail" aria-label="Этапы">{rail}</nav></header>\n'
            f'<main class="wrap stages">{"".join(blocks)}</main>\n'
            f'<div class="wrap">{brand.footer_html()}</div>\n</body>\n</html>\n')


def write(out_dir: Path | None = None) -> list[Path]:
    out_dir = out_dir or project_root() / "docs"
    items = registry.explain_all()
    md, html = out_dir / "how-it-works.md", out_dir / "how-it-works.html"
    md.write_text(build_md(items), encoding="utf-8")
    html.write_text(build_html(items), encoding="utf-8")
    return [md, html]


MAP_TAIL = """## Режимы

- **desk** — кабинет: агенты работают полностью сами.
- **hybrid** — кабинет плюс действия человека (например, экспертные интервью).
- **field** — поле: агент готовит кит и прокси, данные приносит человек; без них контрольная точка не проходит.
- **synthesis** — синтез и расчёты на уже собранных данных.

## Заметки о расхождениях в исходниках

- В подписи к карте фаз сквозной методики сказано «9 фаз, 8 ворот», а в тексте перечислены ворота 0–8, то есть девять. Реестр моделирует девять контрольных точек G0–G8, по одной на этап.
- В Basic Theory у этапов Discovery нет пронумерованных заданий; в реестре задания выведены из методов и артефактов и помечены `derived: true`.
"""


def _stage_label(sid: str) -> str:
    return sid.replace("M-", "М-")


def build_map(reg: registry.Registry) -> str:
    out = ["# Карта методики: этапы, задания и контрольные точки", "",
           "Соответствие девяти этапов сквозного исследования (F0–F8) этапам Discovery (D1–D8, Basic Theory) и "
           "маркетинговой цепочки (A1–D15). Таблица собирается из `methodology/registry/` командой "
           "`mros render guide`; источник методики — документы в `docs/sources/`.", "",
           "| Код | Этап | Главный вопрос | Discovery | Маркетинг | Режим | Контрольная точка и пороги |",
           "|---|---|---|---|---|---|---|"]
    for ph in reg.phases():
        disc = ", ".join(s for s in ph["stages"] if s.startswith("D")) or "—"
        mkt = ", ".join(_stage_label(s) for s in ph["stages"] if s.startswith("M-")) or "—"
        g = ph["gate"]
        th = "; ".join(f"{t['metric']} {t['op']} {t['value']}" for t in g["thresholds"]) or "качественный критерий"
        out.append(f"| {ph['id']} | {ph['public_name_ru']} | {ph['main_question_ru']} | {disc} | {mkt} | "
                   f"{ph['autonomy']} | {g['id']} {g['public_name_ru']}: {th} |")
    out += ["", "## Возвраты", ""]
    out += [f"- {ph['id']} {ph['public_name_ru']} → {ph['returns']['to']}: {ph['returns']['when_ru']}"
            for ph in reg.phases() if "returns" in ph]
    out += ["", "## Маркетинговая цепочка по блокам", ""]
    for block in reg.tracks["tracks"]["marketing"]["blocks"]:
        names = ", ".join(f"{s} {reg.stage(s)['title_ru']}" for s in block["stages"])
        out.append(f"- **{block['id']} — {block['title_ru']}:** {names}")
    out += ["", "## Discovery", ""]
    out += [f"- {s} {reg.stage(s)['title_ru']} — режим {reg.stage(s)['autonomy']}"
            for s in reg.tracks["tracks"]["discovery"]["stages"]]
    out += ["", MAP_TAIL]
    return "\n".join(out)


def write_all(out_dir: Path | None = None) -> list[Path]:
    out_dir = out_dir or project_root() / "docs"
    written = write(out_dir)
    path = out_dir / "methodology-map.md"
    path.write_text(build_map(registry.load()), encoding="utf-8")
    return written + [path]
