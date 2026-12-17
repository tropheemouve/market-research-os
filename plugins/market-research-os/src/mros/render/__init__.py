"""`mros render`: the research artifact index.html (default), legacy stage reports, the chart gallery, the guide."""

from __future__ import annotations

from ..console import CliError, echo, err
from ..paths import project_root
from ..workspace import open_ws
from . import artifact, gallery, guide, html


def build_gallery() -> str:
    cards = []
    for kind, normal, worst in gallery.samples():
        cards.append(f'<h2 id="{kind}">{html.esc(kind)}</h2><div class="gallery-grid">'
                     f"{html.chart_card(normal)}{html.chart_card(worst)}</div>")
    inner = ('<main class="report"><header class="report-head"><p class="kicker">market-research-os · галерея</p>'
             "<h1>Галерея графиков отчётов</h1><p class=\"meta\"><span>Каждый тип: обычные данные и крайний "
             "случай (длинные подписи, нули, отрицательные значения, много элементов). Данные — примеры, "
             "не доказательства.</span></p></header>"
             f'<article class="body">{"".join(cards)}</article></main>')
    return html.page("Галерея графиков", inner)


def cmd_render(args) -> int:
    if args.target == "guide":
        for p in guide.write_all():
            echo(str(p))
        return 0
    if args.target == "gallery":
        out = project_root() / "examples" / "chart-gallery.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(build_gallery(), encoding="utf-8")
        echo(str(out))
        return 0
    ws = open_ws(args.target)
    problems: list[str] = []
    if args.phase not in (None, "all") and args.phase not in ws.units():
        raise CliError("UNKNOWN_UNIT", f"'{args.phase}' is not a unit of this workspace")
    written = [artifact.write(ws, problems)]
    if args.stage_html or args.phase:
        units = ws.units() if args.phase in (None, "all") else [args.phase]
        written += [p for u in units if (p := html.render_unit(ws, u, problems))]
    if args.final:
        p = html.render_final(ws, problems)
        if p:
            written.append(p)
    for p in written:
        echo(str(p))
    for prob in problems:
        err(f"WARNING {prob}")
    return 1 if problems else 0


def register(sub) -> None:
    p = sub.add_parser("render", help="render reports (workspace), the chart gallery ('gallery') or the guide ('guide')")
    p.add_argument("target", help="workspace path, 'gallery' or 'guide'")
    p.add_argument("--phase", help="unit (F1) or 'all' (default)")
    p.add_argument("--final", action="store_true", help="also render final/executive-summary.md")
    p.add_argument("--stage-html", action="store_true", help="also write the legacy stages/<unit>/report.html files")
    p.set_defaults(func=cmd_render)
