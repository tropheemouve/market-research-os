"""Deterministic static SVG chart renderers: data JSON → (svg, table_html).

Mark specs follow the `dataviz` skill: bars ≤24px with a 4px rounded data-end, 2px lines, ≥8px markers with a 2px
surface ring, hairline solid grids, 2px surface gaps, colours by role via CSS custom properties (light/dark),
text always in ink tokens, a legend for ≥2 series, selective direct labels, a table view for every chart.
Visual grammar (conclusion-as-title card, unit line, grey ladder + one accent, sqrt for areas) is borrowed from
lieflat-charts as ideas only — no code from it is used (its licence is PolyForm Noncommercial).
"""

from __future__ import annotations

import math
from xml.sax.saxutils import escape

from .fmt import CURRENCY, fmt_compact, fmt_num, fmt_share, fmt_value, scale_of
from .theme import MAX_LINE_SERIES, MAX_SCATTER_SERIES, series

W = 720
FONT = 12
SMALL = 11
GLYPH = 0.57  # conservative average glyph width (em) for Cyrillic in a system sans (browser-verified)
LEVEL_RU = {"low": "низкая", "medium": "средняя", "high": "высокая"}
LEVEL_N = {"low": 1, "medium": 2, "high": 3}


class Fallback(Exception):
    """Raised when a data shape cannot be drawn legibly; the card shows the table instead."""


# ───────────────────────── primitives ─────────────────────────

def c(x: float) -> str:
    s = f"{x:.1f}"
    return s[:-2] if s.endswith(".0") else s


def esc(s) -> str:
    return escape(str(s), {'"': "&quot;"})


def text_width(s: str, size: float = FONT) -> float:
    return len(s) * size * GLYPH


def wrap(s: str, max_px: float, size: float = FONT, max_lines: int = 2) -> list[str]:
    words, lines, cur = str(s).split(), [], ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if text_width(cand, size) <= max_px or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(".,;:") + "…"
    limit = max(4, int(max_px / (size * GLYPH)))
    return [ln if len(ln) <= limit else ln[: limit - 1] + "…" for ln in lines]


def text(x, y, s, size=FONT, color="ink-2", anchor="start", weight=None, extra="") -> str:
    x = min(max(float(x), 0.0), float(W))
    w = f' font-weight="{weight}"' if weight else ""
    return (f'<text x="{c(x)}" y="{c(y)}" font-size="{size}" text-anchor="{anchor}"{w} '
            f'style="fill:var(--{color})"{extra}>{esc(s)}</text>')


def lines_text(x, y, lines, size=FONT, color="ink-2", anchor="start", weight=None, lh=None) -> str:
    lh = lh or size * 1.25
    return "".join(text(x, y + i * lh, ln, size, color, anchor, weight) for i, ln in enumerate(lines))


def title_el(s: str) -> str:
    return f"<title>{esc(s)}</title>"


def hbar(x0: float, x1: float, y: float, h: float, fill: str, tip: str = "") -> str:
    """Horizontal bar from x0 (baseline, square) to x1 (data end, 4px rounded)."""
    length = abs(x1 - x0)
    if length < 0.5:
        return ""
    r = min(4.0, h / 2, length / 2)
    if x1 >= x0:
        d = (f"M{c(x0)} {c(y)}H{c(x1 - r)}Q{c(x1)} {c(y)} {c(x1)} {c(y + r)}V{c(y + h - r)}"
             f"Q{c(x1)} {c(y + h)} {c(x1 - r)} {c(y + h)}H{c(x0)}Z")
    else:
        d = (f"M{c(x0)} {c(y)}H{c(x1 + r)}Q{c(x1)} {c(y)} {c(x1)} {c(y + r)}V{c(y + h - r)}"
             f"Q{c(x1)} {c(y + h)} {c(x1 + r)} {c(y + h)}H{c(x0)}Z")
    return f'<path d="{d}" style="fill:{fill}">{title_el(tip) if tip else ""}</path>'


def dot(x, y, fill, r=4.5, tip="") -> str:
    return (f'<circle cx="{c(x)}" cy="{c(y)}" r="{c(r)}" style="fill:{fill};stroke:var(--surface);stroke-width:2">'
            f'{title_el(tip) if tip else ""}</circle>')


def hline(x0, x1, y, color="grid") -> str:
    return f'<line x1="{c(x0)}" y1="{c(y)}" x2="{c(x1)}" y2="{c(y)}" style="stroke:var(--{color});stroke-width:1"/>'


def vline(x, y0, y1, color="grid") -> str:
    return f'<line x1="{c(x)}" y1="{c(y0)}" x2="{c(x)}" y2="{c(y1)}" style="stroke:var(--{color});stroke-width:1"/>'


def polyline(points, color, width=2.0, tip="") -> str:
    pts = " ".join(f"{c(x)},{c(y)}" for x, y in points)
    return (f'<polyline points="{pts}" style="fill:none;stroke:{color};stroke-width:{width};stroke-linejoin:round;'
            f'stroke-linecap:round">{title_el(tip) if tip else ""}</polyline>')


def svg(h: float, body: str, label: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {c(h)}" class="chart" role="img" '
            f'aria-label="{esc(label)}" font-family="system-ui, -apple-system, Segoe UI, Roboto, sans-serif">'
            f"{body}</svg>")


def legend(items: list[tuple[str, str]], x: float, y: float) -> str:
    out, cx = [], x
    for name, color in items:
        label = wrap(name, 160, SMALL, 1)[0]
        if cx + 16 + text_width(label, SMALL) > W - 8:
            cx, y = x, y + 18
        out.append(f'<rect x="{c(cx)}" y="{c(y - 9)}" width="10" height="10" rx="2" style="fill:{color}"/>')
        out.append(text(cx + 14, y, label, SMALL, "ink-2"))
        cx += 14 + text_width(label, SMALL) + 18
    return "".join(out)


def nice_ticks(lo: float, hi: float, n: int = 5) -> list[float]:
    if hi == lo:
        hi = lo + 1
    raw = (hi - lo) / max(n - 1, 1)
    mag = 10 ** math.floor(math.log10(raw))
    step = min((s * mag for s in (1, 2, 2.5, 5, 10) if s * mag >= raw), default=raw)
    start = math.floor(lo / step) * step
    ticks, t = [], start
    while t <= hi + step * 0.5 and len(ticks) < 12:
        ticks.append(round(t, 10))
        t += step
    return ticks


def scale(lo, hi, a, b):
    span = (hi - lo) or 1.0
    return lambda v: a + (float(v) - lo) / span * (b - a)


def table(headers: list[str], rows: list[list[str]]) -> str:
    head = "".join(f"<th>{esc(h)}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{esc(v)}</td>" for v in r) + "</tr>" for r in rows)
    return f'<table class="data-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def _unit(spec) -> str | None:
    return spec.get("currency") or spec.get("unit")


# ───────────────────────── chart types ─────────────────────────

def render_tam(spec):
    levels = spec["data"]["levels"]
    unit = _unit(spec)
    top = max(float(levels[0]["value"]), 1e-9)
    side_max, x0, base = 230.0, 24.0, 268.0
    body, steps = [], ["seq-1", "seq-2", "seq-3", "seq-4"]
    for i, lv in enumerate(levels):
        side = max(6.0, side_max * math.sqrt(max(float(lv["value"]), 0.0) / top))
        body.append(f'<rect x="{c(x0)}" y="{c(base - side)}" width="{c(side)}" height="{c(side)}" rx="3" '
                    f'style="fill:var(--{steps[min(i, 3)]});stroke:var(--surface);stroke-width:2">'
                    f'{title_el(lv["label"] + ": " + fmt_value(lv["value"], unit))}</rect>')
    rows = []
    for i, lv in enumerate(levels):
        side = max(6.0, side_max * math.sqrt(max(float(lv["value"]), 0.0) / top))
        ly = 46 + i * 78
        body.append(f'<line x1="{c(x0 + side)}" y1="{c(base - side)}" x2="296" y2="{c(ly - 4)}" '
                    f'style="stroke:var(--axis);stroke-width:1"/>')
        body.append(text(304, ly, f"{lv['label']} — {fmt_value(lv['value'], unit)}", FONT + 2, "ink-1", weight=600))
        share = "100 %" if i == 0 else (
            f"{fmt_share(float(lv['value']) / float(levels[i - 1]['value']))} от {levels[i - 1]['label']}"
            if float(levels[i - 1]["value"]) else "—")
        note = wrap(lv.get("note", ""), 390, SMALL, 2) if lv.get("note") else []
        body.append(lines_text(304, ly + 18, [share] + note, SMALL, "ink-3"))
        rows.append([lv["label"], fmt_value(lv["value"], unit), share, lv.get("note", "")])
    body.append(text(24, 292, "площадь квадрата пропорциональна значению", SMALL, "ink-3"))
    return svg(300, "".join(body), spec["title"]), table(["Уровень", "Значение", "Доля", "Комментарий"], rows)


def render_tornado(spec):
    d = spec["data"]
    unit = d.get("output_unit") or _unit(spec)
    base = float(d["base_value"])
    rows = sorted(d["rows"], key=lambda r: abs(float(r["out_high"]) - float(r["out_low"])), reverse=True)
    if len(rows) > 14:
        raise Fallback("слишком много факторов")
    vals = [base] + [float(r[k]) for r in rows for k in ("out_low", "out_high")]
    lo, hi = min(vals), max(vals)
    pad = (hi - lo) * 0.06 or abs(hi) * 0.1 or 1
    sx = scale(lo - pad, hi + pad, 300, 590)
    h = 56 + len(rows) * 46 + 20
    body = [text(sx(base), 22, f"База: {fmt_value(base, unit)}", SMALL, "ink-2", "middle"),
            vline(sx(base), 30, h - 16, "axis")]
    for i, r in enumerate(rows):
        y = 44 + i * 46
        body.append(lines_text(8, y + 4, wrap(r["label"], 200, FONT, 1), FONT, "ink-1"))
        body.append(text(8, y + 20, f"{fmt_num(r['low'], 2)} → {fmt_num(r['high'], 2)}", SMALL, "ink-3"))
        for key in ("out_low", "out_high"):
            v = float(r[key])
            color = "var(--s1)" if v >= base else "var(--neg-2)"
            body.append(hbar(sx(base), sx(v), y, 18, color, f"{r['label']}: {fmt_value(v, unit)}"))
            anchor = "start" if v >= base else "end"
            off = 6 if v >= base else -6
            if abs(sx(v) - sx(base)) > 0.5:
                body.append(text(sx(v) + off, y + 13, fmt_value(v, unit), SMALL, "ink-2", anchor))
    body.append(legend([("выше базы", "var(--s1)"), ("ниже базы", "var(--neg-2)")], 300, h - 4))
    trows = [[r["label"], fmt_num(r["low"], 2), fmt_num(r["high"], 2), fmt_value(r["out_low"], unit),
              fmt_value(r["out_high"], unit)] for r in rows]
    return (svg(h + 8, "".join(body), spec["title"]),
            table(["Допущение", "Низкое", "Высокое", "Результат (низкое)", "Результат (высокое)"], trows))


def _money_range(lo: float, hi: float, cur: str) -> str:
    """Both ends in the scale of the upper end: «0,8–1,5 тыс ₽», never the misleading «800–1,5 тыс ₽»."""
    factor, name = scale_of(hi)
    sym = CURRENCY.get(cur, cur)
    unit = f"\u00a0{name}" if name else ""
    return f"{fmt_num(lo / factor)}–{fmt_num(hi / factor)}{unit}\u00a0{sym}"


def render_price_ladder(spec):
    d = spec["data"]
    cur = spec.get("currency") or "RUB"
    items = sorted(d["items"], key=lambda it: (float(it["low"]) + float(it.get("high", it["low"]))) / 2)
    if len(items) > 18:
        raise Fallback("слишком много альтернатив")
    vals = [float(it["low"]) for it in items] + [float(it.get("high", it["low"])) for it in items]
    ticks = nice_ticks(min(0.0, min(vals)), max(vals))
    sx = scale(ticks[0], ticks[-1], 250, 600)
    h = 40 + len(items) * 32 + 10
    body = []
    for t in ticks:
        body.append(vline(sx(t), 28, h - 8))
        body.append(text(sx(t), 20, fmt_compact(t), SMALL, "ink-3", "middle"))
    trows = []
    for i, it in enumerate(items):
        y = 46 + i * 32
        lo, hi = float(it["low"]), float(it.get("high", it["low"]))
        hl = bool(it.get("highlight"))
        color = "var(--accent)" if hl else "var(--muted-mark)"
        body.append(text(8, y + 4, wrap(it["label"], 228, FONT, 1)[0], FONT, "ink-1" if hl else "ink-2",
                         weight=600 if hl else None))
        if hi > lo:
            body.append(f'<line x1="{c(sx(lo))}" y1="{c(y)}" x2="{c(sx(hi))}" y2="{c(y)}" '
                        f'style="stroke:{color};stroke-width:2;stroke-linecap:round"/>')
        tip = f"{it['label']}: {fmt_value(lo, cur)}" + (f"–{fmt_value(hi, cur)}" if hi > lo else "")
        body.append(dot(sx(lo), y, color, tip=tip))
        if hi > lo:
            body.append(dot(sx(hi), y, color, tip=tip))
        label = fmt_value(lo, cur) if hi <= lo else _money_range(lo, hi, cur)
        body.append(text(sx(hi) + 10, y + 4, label, SMALL, "ink-2"))
        trows.append([it["label"], fmt_value(lo, cur), fmt_value(hi, cur) if hi > lo else "—", it.get("basis", "")])
    return svg(h, "".join(body), spec["title"]), table(["Альтернатива", "От", "До", "Основа сравнения"], trows)


def render_strategy_canvas(spec):
    d = spec["data"]
    factors, players = d["factors"], d["players"]
    if len(factors) > 12 or len(players) > 8:
        raise Fallback("слишком много факторов или игроков")
    top_v = float(d.get("scale_max", 10))
    n = len(factors)
    edge = min(110.0, 40.0 + 300.0 / max(n, 1))  # few factors → wider labels need room at the edges
    x_a, x_b, y_a, y_b = edge, W - edge, 70.0, 250.0
    step = (x_b - x_a) / max(n - 1, 1)
    sx = (lambda i: x_a + i * step) if len(factors) > 1 else (lambda i: (x_a + x_b) / 2)
    sy = scale(0, top_v, y_b, y_a)
    body = [hline(x_a - 10, x_b + 10, sy(v)) for v in (0, top_v / 2, top_v)]
    body.append(text(x_a - 14, sy(top_v) + 4, fmt_num(top_v), SMALL, "ink-3", "end"))
    body.append(text(x_a - 14, sy(0) + 4, "0", SMALL, "ink-3", "end"))
    ordered = sorted(players, key=lambda p: not p.get("highlight"))
    colors, leg = {}, []
    for i, p in enumerate(ordered):
        colors[p["name"]] = series(i + 1) if i < MAX_LINE_SERIES else "var(--muted-mark)"
        leg.append((p["name"], colors[p["name"]]))
    for p in reversed(ordered):
        pts = [(sx(i), sy(float(v))) for i, v in enumerate(p["values"])]
        width = 2.5 if p.get("highlight") else 2.0
        body.append(polyline(pts, colors[p["name"]], width, p["name"]))
        for (x, y), v, f in zip(pts, p["values"], factors, strict=False):
            body.append(dot(x, y, colors[p["name"]], 4, f"{p['name']} · {f}: {fmt_num(v)}"))
    label_w = min(max(step - 8, 50), 2 * edge - 16)
    for i, f in enumerate(factors):
        body.append(lines_text(sx(i), y_b + 22, wrap(f, label_w, SMALL, 3), SMALL, "ink-2", "middle"))
    body.append(legend(leg, 40, 26))
    h = y_b + 22 + 3 * 14 + 10
    trows = [[p["name"]] + [fmt_num(v) for v in p["values"]] for p in players]
    return svg(h, "".join(body), spec["title"]), table(["Игрок"] + factors, trows)


def render_perceptual_map(spec):
    d = spec["data"]
    pts = d["points"]
    if len(pts) > 20:
        raise Fallback("слишком много точек")
    m = max([1.0] + [abs(float(p[k])) for p in pts for k in ("x", "y")])
    x_a, x_b, y_a, y_b = 150.0, 570.0, 34.0, 394.0
    sx, sy = scale(-m, m, x_a, x_b), scale(-m, m, y_b, y_a)
    body = [f'<rect x="{c(x_a)}" y="{c(y_a)}" width="{c(x_b - x_a)}" height="{c(y_b - y_a)}" rx="4" '
            f'style="fill:none;stroke:var(--grid);stroke-width:1"/>',
            vline(sx(0), y_a, y_b, "axis"), hline(x_a, x_b, sy(0), "axis")]
    xa, ya = d["x_axis"], d["y_axis"]
    body.append(lines_text(x_a - 8, sy(0) + 4, wrap(xa["low"], 130, SMALL, 2), SMALL, "ink-3", "end"))
    body.append(lines_text(x_b + 8, sy(0) + 4, wrap(xa["high"], 140, SMALL, 2), SMALL, "ink-3", "start"))
    body.append(text(sx(0), y_a - 12, ya["high"], SMALL, "ink-3", "middle"))
    body.append(text(sx(0), y_b + 22, ya["low"], SMALL, "ink-3", "middle"))
    placed: list[tuple[float, float, float, float]] = []
    coloured, hidden = 0, 0
    for p in sorted(pts, key=lambda p: not p.get("highlight")):
        x, y = sx(float(p["x"])), sy(float(p["y"]))
        if p.get("highlight") and coloured < MAX_SCATTER_SERIES:
            coloured += 1
            color = series(coloured)
        else:
            color = "var(--muted-mark)"
        body.append(dot(x, y, color, 5, f"{p['label']}: ({fmt_num(p['x'], 2)}; {fmt_num(p['y'], 2)})"))
        label = wrap(p["label"], 130, SMALL, 1)[0]
        lw = text_width(label, SMALL)
        for dx, dy, anchor in ((9, 4, "start"), (-9, 4, "end"), (0, -10, "middle"), (0, 17, "middle")):
            bx = x + dx if anchor == "start" else x + dx - lw if anchor == "end" else x - lw / 2
            box = (bx, y + dy - 10, bx + lw, y + dy + 2)
            if all(box[2] < b[0] or box[0] > b[2] or box[3] < b[1] or box[1] > b[3] for b in placed):
                break
        else:
            hidden += 1  # no free spot: never stack labels; the tooltip and the table carry identity
            continue
        placed.append(box)
        body.append(text(x + dx, y + dy, label, SMALL, "ink-1" if p.get("highlight") else "ink-2", anchor,
                         600 if p.get("highlight") else None))
    if hidden:
        body.append(text(x_a, y_b + 40, f"подписи {hidden} точек скрыты из-за наложения — см. таблицу данных",
                         SMALL, "ink-3"))
    trows = [[p["label"], fmt_num(p["x"], 2), fmt_num(p["y"], 2)] for p in pts]
    return (svg(y_b + (48 if hidden else 32), "".join(body), spec["title"]),
            table(["Игрок", f"{xa['low']} → {xa['high']}", f"{ya['low']} → {ya['high']}"], trows))


def render_five_forces(spec):
    forces = spec["data"]["forces"]
    body, trows = [], []
    for i, f in enumerate(forces):
        y = 18 + i * 48
        n = LEVEL_N[f["level"]]
        body.append(lines_text(8, y + 12, wrap(f["name"], 270, FONT, 2), FONT, "ink-1"))
        for k in range(3):
            fill = f"var(--seq-{k + 1})" if k < n else "var(--seq-track)"
            body.append(f'<rect x="{c(300 + k * 82)}" y="{c(y)}" width="80" height="16" rx="3" style="fill:{fill}">'
                        f'{title_el(f["name"] + ": " + LEVEL_RU[f["level"]])}</rect>')
        body.append(text(556, y + 12, LEVEL_RU[f["level"]], FONT, "ink-1", weight=600))
        body.append(text(640, y + 12, f"фактов: {f.get('facts', 0)}", SMALL, "ink-3"))
        trows.append([f["name"], LEVEL_RU[f["level"]], str(f.get("facts", 0)), f.get("note", "")])
    return (svg(26 + len(forces) * 48, "".join(body), spec["title"]),
            table(["Сила", "Оценка", "Фактов", "Комментарий"], trows))


def _signed_fill(sign: str, strength: int) -> tuple[str, str]:
    k = 1 if strength <= 2 else 2 if strength == 3 else 3
    return (f"var(--seq-{k})", f"var(--on-seq-{k})") if sign == "+" else (f"var(--neg-{k})", f"var(--on-neg-{k})")


def render_pestel(spec):
    factors = spec["data"]["factors"]
    body, trows = [], []
    for i, f in enumerate(factors):
        y = 10 + i * 74
        body.append(text(8, y + 22, f["key"], FONT + 4, "ink-1", weight=700))
        name_x = 8 + text_width(f["key"], FONT + 4) + 6
        body.append(lines_text(name_x, y + 22, wrap(f["name_ru"], 146 - name_x, SMALL, 2), SMALL, "ink-2"))
        items = sorted(f["items"], key=lambda it: (it["sign"] != "+", -int(it["strength"])))
        shown = items[:5] if len(items) <= 5 else items[:4]
        for j, it in enumerate(shown):
            x = 150 + j * 112
            fill, ink = _signed_fill(it["sign"], int(it["strength"]))
            body.append(f'<rect x="{c(x)}" y="{c(y)}" width="108" height="66" rx="4" style="fill:{fill}">'
                        f'{title_el(it["text"])}</rect>')
            sign = "+" if it["sign"] == "+" else "−"
            body.append(f'<text x="{c(x + 8)}" y="{c(y + 15)}" font-size="{SMALL}" font-weight="700" '
                        f'style="fill:{ink}">{sign}{int(it["strength"])}</text>')
            for k, ln in enumerate(wrap(it["text"], 94, SMALL, 3)):
                body.append(f'<text x="{c(x + 8)}" y="{c(y + 31 + k * 13)}" font-size="{SMALL}" '
                            f'style="fill:{ink}">{esc(ln)}</text>')
        if len(items) > 5:
            body.append(text(150 + 4 * 112 + 8, y + 31, f"+{len(items) - 4} ещё (в таблице)", SMALL, "ink-3"))
        for it in items:
            trows.append([f["key"], f["name_ru"], ("+" if it["sign"] == "+" else "−") + str(it["strength"]),
                          it["text"], it.get("horizon", "")])
    h = 18 + len(factors) * 74
    return svg(h, "".join(body), spec["title"]), table(["Фактор", "Группа", "Влияние", "Пункт", "Горизонт"], trows)


def render_scorecard(spec):
    d = spec["data"]
    crit = d["criteria"]
    max_w = max(float(x["weight"]) for x in crit)
    body, trows = [], []
    for i, x in enumerate(crit):
        y = 14 + i * 30
        pts = float(x["weight"]) * float(x["score"]) / 5
        body.append(text(8, y + 12, wrap(x["name"], 250, FONT, 1)[0], FONT, "ink-1"))
        track = 300 * float(x["weight"]) / max_w
        body.append(hbar(270, 270 + track, y, 16, "var(--neutral)"))
        body.append(hbar(270, 270 + 300 * pts / max_w, y, 16, "var(--accent)", f"{x['name']}: {x['score']} из 5"))
        body.append(text(270 + track + 8, y + 12, f"{fmt_num(pts)} из {fmt_num(x['weight'])}", SMALL, "ink-2"))
        if x.get("stop"):
            body.append(text(W - 8, y + 12, "⚠ стоп-правило", SMALL, "ink-1", "end"))
        trows.append([x["name"], fmt_num(x["weight"]), str(x["score"]), fmt_num(pts), "да" if x.get("stop") else ""])
    y = 26 + len(crit) * 30
    total = float(d["total"])
    sx = scale(0, 100, 270, 670)
    body.append(text(8, y + 14, "Итог", FONT + 1, "ink-1", weight=700))
    body.append(hbar(270, 670, y, 20, "var(--neutral)"))
    body.append(hbar(270, sx(total), y, 20, "var(--accent)", f"Итог: {fmt_num(total)}"))
    for t, name in ((d.get("thresholds", {}).get("pivot", 50), "50"), (d.get("thresholds", {}).get("go", 70), "70")):
        body.append(f'<line x1="{c(sx(t))}" y1="{c(y - 4)}" x2="{c(sx(t))}" y2="{c(y + 24)}" '
                    f'style="stroke:var(--ink-1);stroke-width:1.5"/>')
        body.append(text(sx(t), y + 38, name, SMALL, "ink-3", "middle"))
    verdict = {"go": "go", "conditional_or_pivot": "go с условиями / pivot", "kill": "kill"}.get(d.get("verdict"), "")
    body.append(text(8, y + 32, f"{fmt_num(total)} из 100 · {verdict}", FONT, "ink-1", weight=600))
    trows.append(["Итог", "100", "", fmt_num(total), verdict])
    return (svg(y + 48, "".join(body), spec["title"]),
            table(["Критерий", "Вес", "Балл 1–5", "Очки", "Стоп-правило"], trows))


def render_evidence_ladder(spec):
    d = spec["data"]
    levels = sorted(d["levels"], key=lambda x: -int(x["level"]))
    top = max([1] + [int(x["count"]) for x in levels])
    highest = d.get("highest")
    body, trows = [], []
    for i, lv in enumerate(levels):
        y = 14 + i * 34
        hl = highest is not None and int(lv["level"]) == int(highest)
        body.append(text(8, y + 13, f"{lv['level']} · {lv['name']}", FONT, "ink-1", weight=600 if hl else None))
        x1 = 230 + 300 * int(lv["count"]) / top
        body.append(hbar(230, x1, y, 18, "var(--accent)" if hl else "var(--muted-mark)", f"{lv['name']}: {lv['count']}"))
        body.append(text(max(x1, 230) + 8, y + 13, str(lv["count"]) + (" · высший уровень" if hl else ""),
                         SMALL, "ink-2"))
        trows.append([str(lv["level"]), lv["name"], str(lv["count"]), "да" if hl else ""])
    return (svg(22 + len(levels) * 34, "".join(body), spec["title"]),
            table(["Уровень", "Тип доказательства", "Количество", "Высший"], trows))


def render_van_westendorp(spec):
    d = spec["data"]
    cur = spec.get("currency") or "RUB"
    curves = d["curves"]
    prices = [float(p["price"]) for p in curves]
    sx = scale(min(prices), max(prices), 60, 690)
    sy = scale(0, 1, 250, 40)
    body = [hline(60, 690, sy(v)) for v in (0, 0.5, 1)]
    body += [text(52, sy(v) + 4, fmt_share(v, 0), SMALL, "ink-3", "end") for v in (0, 0.5, 1)]
    pts = d.get("points", {})
    if pts.get("PMC") is not None and pts.get("PME") is not None:
        x0, x1 = sx(float(pts["PMC"])), sx(float(pts["PME"]))
        body.append(f'<rect x="{c(min(x0, x1))}" y="40" width="{c(abs(x1 - x0))}" height="210" '
                    f'style="fill:var(--accent);fill-opacity:0.1"/>')
    names = [("too_cheap", "слишком дёшево"), ("cheap", "выгодно"), ("expensive", "дорого"),
             ("too_expensive", "слишком дорого")]
    for i, (key, name) in enumerate(names, 1):
        body.append(polyline([(sx(float(p["price"])), sy(float(p[key]))) for p in curves], series(i), 2, name))
    for t in nice_ticks(min(prices), max(prices), 6):
        if min(prices) <= t <= max(prices):
            body.append(text(sx(t), 268, fmt_compact(t), SMALL, "ink-3", "middle"))
    for key in ("PMC", "OPP", "IPP", "PME"):
        if pts.get(key) is not None:
            body.append(vline(sx(float(pts[key])), 40, 250, "axis"))
    body.append(legend([(n, series(i)) for i, (_, n) in enumerate(names, 1)], 60, 22))
    line = " · ".join(f"{k} {fmt_value(pts[k], cur)}" for k in ("PMC", "OPP", "IPP", "PME") if pts.get(k) is not None)
    body.append(text(60, 290, line, FONT, "ink-1", weight=600))
    body.append(text(60, 308, "закрашено: диапазон приемлемых цен [PMC; PME]", SMALL, "ink-3"))
    trows = [[fmt_value(p["price"], cur)] + [fmt_share(float(p[k])) for k, _ in names] for p in curves]
    return svg(318, "".join(body), spec["title"]), table(["Цена"] + [n for _, n in names], trows)


def render_scenarios(spec):
    d = spec["data"]
    unit = _unit(spec)
    xs, sc = d["x_labels"], d["scenarios"]
    allv = [float(v) for k in ("pessimistic", "base", "optimistic") for v in sc[k]]
    ticks = nice_ticks(min(0.0, min(allv)), max(allv))
    def sx(i):
        return 60 + i * (440 / max(len(xs) - 1, 1))
    sy = scale(ticks[0], ticks[-1], 250, 40)
    body = [hline(60, 500, sy(t)) for t in ticks]
    body += [text(52, sy(t) + 4, fmt_compact(t), SMALL, "ink-3", "end") for t in ticks]
    up = [(sx(i), sy(float(v))) for i, v in enumerate(sc["optimistic"])]
    dn = [(sx(i), sy(float(v))) for i, v in enumerate(sc["pessimistic"])]
    poly = " ".join(f"{c(x)},{c(y)}" for x, y in up + dn[::-1])
    body.append(f'<polygon points="{poly}" style="fill:var(--accent);fill-opacity:0.12"/>')
    body.append(polyline(up, "var(--axis)", 1.2, "оптимистичный"))
    body.append(polyline(dn, "var(--axis)", 1.2, "пессимистичный"))
    base = [(sx(i), sy(float(v))) for i, v in enumerate(sc["base"])]
    body.append(polyline(base, "var(--accent)", 2, "базовый"))
    body.append(dot(*base[-1], "var(--accent)", 4.5))
    for i, lab in enumerate(xs):
        body.append(text(sx(i), 268, lab, SMALL, "ink-3", "middle"))
    ends = [("optimistic", "оптимистичный", up[-1]), ("base", "базовый", base[-1]),
            ("pessimistic", "пессимистичный", dn[-1])]
    label_y, last = [], -1e9
    for _, _, (_, y) in sorted(ends, key=lambda e: e[2][1]):
        last = max(y + 4, last + 14)
        label_y.append(last)
    for (key, name, (x, y)), ly in zip(sorted(ends, key=lambda e: e[2][1]), label_y, strict=True):
        if abs(ly - (y + 4)) > 1:
            body.append(f'<line x1="{c(x + 4)}" y1="{c(y)}" x2="{c(x + 12)}" y2="{c(ly - 4)}" '
                        f'style="stroke:var(--axis);stroke-width:1"/>')
        body.append(text(x + 14, ly, f"{name}: {fmt_value(sc[key][-1], unit)}", SMALL,
                         "ink-1" if key == "base" else "ink-2"))
    body.append(legend([("базовый сценарий", "var(--accent)"), ("коридор пессимистичный–оптимистичный",
                                                                  "var(--seq-track)")], 60, 22))
    trows = [[lab] + [fmt_value(sc[k][i], unit) for k in ("pessimistic", "base", "optimistic")]
             for i, lab in enumerate(xs)]
    return svg(282, "".join(body), spec["title"]), table(["Период", "Пессимистичный", "Базовый", "Оптимистичный"],
                                                         trows)


def render_funnel(spec):
    steps = spec["data"]["steps"]
    unit = _unit(spec)
    top = max([1.0] + [float(s["value"]) for s in steps])
    body, trows = [], []
    for i, s in enumerate(steps):
        y = 14 + i * 40
        v = float(s["value"])
        body.append(text(8, y + 13, wrap(s["label"], 210, FONT, 1)[0], FONT, "ink-1"))
        x1 = 230 + 380 * v / top
        body.append(hbar(230, x1, y, 20, "var(--accent)", f"{s['label']}: {fmt_value(v, unit)}"))
        conv = ""
        if i and float(steps[i - 1]["value"]):
            conv = fmt_share(v / float(steps[i - 1]["value"]))
            body.append(text(max(x1, 230) + 8, y + 14, f"{fmt_value(v, unit)} · {conv} от шага выше", SMALL, "ink-2"))
        else:
            body.append(text(max(x1, 230) + 8, y + 14, fmt_value(v, unit), SMALL, "ink-2"))
        trows.append([s["label"], fmt_value(v, unit), conv])
    return (svg(22 + len(steps) * 40, "".join(body), spec["title"]),
            table(["Шаг", "Значение", "Конверсия от шага выше"], trows))


def render_bar(spec):
    d = spec["data"]
    unit = _unit(spec)
    items = list(d["items"])
    if len(items) > 20:
        raise Fallback("слишком много элементов")
    if d.get("sort", True):
        items.sort(key=lambda it: -float(it["value"]))
    vals = [float(it["value"]) for it in items]
    lo, hi = min(0.0, min(vals)), max(0.0, max(vals))
    sx = scale(lo, hi if hi > lo else lo + 1, 250 if lo < 0 else 230, 600)
    zero = sx(0)
    body = [vline(zero, 6, 14 + len(items) * 30, "axis")]
    hl = d.get("highlight")
    trows = []
    for i, it in enumerate(items):
        y = 12 + i * 30
        v = float(it["value"])
        color = "var(--accent)" if (hl is None or it["label"] == hl) else "var(--muted-mark)"
        body.append(text(8, y + 13, wrap(it["label"], 215, FONT, 1)[0], FONT, "ink-1"))
        body.append(hbar(zero, sx(v), y, 18, color, f"{it['label']}: {fmt_value(v, unit)}"))
        if v >= 0:
            body.append(text(max(sx(v), zero) + 8, y + 13, fmt_value(v, unit), SMALL, "ink-2"))
        else:
            body.append(text(zero + 8, y + 13, fmt_value(v, unit), SMALL, "ink-2"))
        trows.append([it["label"], fmt_value(v, unit)])
    return svg(20 + len(items) * 30, "".join(body), spec["title"]), table(["Элемент", "Значение"], trows)


def render_line(spec):
    d = spec["data"]
    unit = _unit(spec)
    xs, ser = d["x_labels"], d["series"]
    if len(ser) > 8:
        raise Fallback("слишком много рядов")
    allv = [float(v) for s in ser for v in s["values"]]
    ticks = nice_ticks(min(0.0, min(allv)), max(allv))
    def sx(i):
        return (60 + i * (520 / max(len(xs) - 1, 1)))
    sy = scale(ticks[0], ticks[-1], 250, 46)
    body = [hline(60, 580, sy(t)) for t in ticks]
    body += [text(52, sy(t) + 4, fmt_compact(t), SMALL, "ink-3", "end") for t in ticks]
    for i, lab in enumerate(xs):
        body.append(text(sx(i), 268, lab, SMALL, "ink-3", "middle"))
    for k, s in enumerate(ser):
        color = series(k + 1) if k < MAX_LINE_SERIES else "var(--muted-mark)"
        pts = [(sx(i), sy(float(v))) for i, v in enumerate(s["values"])]
        body.append(polyline(pts, color, 2, s["name"]))
        body.append(dot(*pts[-1], color, 4.5, f"{s['name']}: {fmt_value(s['values'][-1], unit)}"))
        if len(ser) <= 4:
            body.append(text(pts[-1][0] + 10, pts[-1][1] + 4, f"{wrap(s['name'], 110, SMALL, 1)[0]}", SMALL, "ink-2"))
    if len(ser) >= 2:
        body.append(legend([(s["name"], series(k + 1) if k < MAX_LINE_SERIES else "var(--muted-mark)")
                            for k, s in enumerate(ser)], 60, 22))
    trows = [[lab] + [fmt_value(s["values"][i], unit) for s in ser] for i, lab in enumerate(xs)]
    return svg(282, "".join(body), spec["title"]), table(["Период"] + [s["name"] for s in ser], trows)


def render_table_heat(spec):
    d = spec["data"]
    cols, rows = d["columns"], d["rows"]
    unit = _unit(spec)
    if len(cols) > 8 or len(rows) > 16:
        raise Fallback("слишком большая матрица")
    vals = [float(v) for r in rows for v in r["values"] if v is not None]
    lo, hi = (min(vals), max(vals)) if vals else (0.0, 1.0)
    diverging = d.get("scale") == "diverging"
    cw = (W - 220) / max(len(cols), 1)
    body = [lines_text(220 + j * cw + cw / 2, 18, wrap(col, cw - 6, SMALL, 2), SMALL, "ink-2", "middle")
            for j, col in enumerate(cols)]
    for i, r in enumerate(rows):
        y = 44 + i * 32
        body.append(text(8, y + 19, wrap(r["label"], 200, FONT, 1)[0], FONT, "ink-1"))
        for j, v in enumerate(r["values"]):
            x = 220 + j * cw
            if v is None:
                fill, ink, label = "var(--neutral)", "var(--ink-3)", "—"
            else:
                v = float(v)
                if diverging:
                    m = max(abs(lo), abs(hi)) or 1
                    k = min(3, 1 + int(abs(v) / m * 2.999))
                    fill, ink = (f"var(--seq-{k})", f"var(--on-seq-{k})") if v >= 0 else (f"var(--neg-{k})",
                                                                                         f"var(--on-neg-{k})")
                else:
                    k = 1 + int((v - lo) / ((hi - lo) or 1) * 3.999)
                    k = min(4, max(1, k))
                    fill, ink = f"var(--seq-{k})", f"var(--on-seq-{k})"
                label = fmt_value(v, unit)
            body.append(f'<rect x="{c(x + 1)}" y="{c(y)}" width="{c(cw - 2)}" height="28" rx="3" style="fill:{fill}">'
                        f'{title_el(r["label"] + " · " + cols[j] + ": " + label)}</rect>')
            body.append(f'<text x="{c(x + cw / 2)}" y="{c(y + 18)}" font-size="{SMALL}" text-anchor="middle" '
                        f'style="fill:{ink}">{esc(label)}</text>')
    trows = [[r["label"]] + [fmt_value(v, unit) if v is not None else "—" for v in r["values"]] for r in rows]
    return svg(52 + len(rows) * 32, "".join(body), spec["title"]), table([""] + cols, trows)


RENDERERS = {
    "tam": render_tam, "tornado": render_tornado, "price_ladder": render_price_ladder,
    "strategy_canvas": render_strategy_canvas, "perceptual_map": render_perceptual_map,
    "five_forces": render_five_forces, "pestel": render_pestel, "scorecard": render_scorecard,
    "evidence_ladder": render_evidence_ladder, "van_westendorp": render_van_westendorp,
    "scenarios": render_scenarios, "funnel": render_funnel, "bar": render_bar, "line": render_line,
    "table_heat": render_table_heat,
}


def render(spec: dict) -> tuple[str | None, str, str | None]:
    """Return (svg or None, table_html, fallback_reason)."""
    try:
        svg_s, tbl = RENDERERS[spec["type"]](spec)
        return svg_s, tbl, None
    except Fallback as fb:
        return None, _fallback_table(spec), str(fb)


def _fallback_table(spec: dict) -> str:
    data = spec["data"]
    key = next((k for k in ("items", "rows", "points", "levels", "steps", "forces", "criteria", "players", "factors")
                if isinstance(data.get(k), list)), None)
    rows = data.get(key, []) if key else []
    if not rows:
        return table(["Данные"], [[str(data)]])
    headers = list(rows[0].keys()) if isinstance(rows[0], dict) else ["Значение"]
    body = [[fmt_num(r.get(h)) if isinstance(r.get(h), int | float) else str(r.get(h, "")) for h in headers]
            if isinstance(r, dict) else [str(r)] for r in rows]
    return table(headers, body)
