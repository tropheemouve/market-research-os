"""Report rendering: stages/<unit>/report.md (+ ```chart blocks, gate.md, ledger) → one self-contained HTML file."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

import yaml
from markdown_it import MarkdownIt

from .. import brand, ledger, registry, schemas
from .. import state as state_mod
from ..clock import today
from ..console import CliError
from ..paths import templates_dir
from ..workspace import Workspace
from . import charts
from .charts import esc
from .fmt import fmt_date, typograph
from .theme import css_tokens

REF_RE = re.compile(r"\[((?:[CSK]\d{4,}(?:\s*[,;]\s*)?)+)\]")
STATUS_RU = {"PENDING": "не начата", "IN_PROGRESS": "в работе", "AWAITING_FIELD_DATA": "ждёт полевых данных",
             "GATE_PENDING": "на воротах", "DONE": "завершена", "BLOCKED": "заблокирована", "SKIPPED": "пропущена"}
KIND_RU = {"fact": "факт", "estimate": "оценка", "assumption": "допущение", "derived": "расчёт"}
CONF_RU = {"high": "высокая", "medium": "средняя", "low": "низкая"}


def page(title: str, inner: str) -> str:
    css = (templates_dir() / "report.css").read_text(encoding="utf-8")
    return ("<!doctype html>\n<html lang=\"ru\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            f"<title>{esc(title)}</title>\n{brand.meta_html()}\n<style>\n{css_tokens()}{css}</style>\n</head>\n<body>\n"
            f"{inner}\n{brand.footer_html()}\n</body>\n</html>\n")


def source_line(spec: dict) -> str:
    parts = []
    if spec.get("source_ids"):
        ids = spec["source_ids"]
        shown = ", ".join(ref_link(s) for s in ids[:12])
        parts.append(shown + (f" и ещё {len(ids) - 12} (в приложении)" if len(ids) > 12 else ""))
    if spec.get("calc_id"):
        parts.append(f'расчёт {ref_link(spec["calc_id"])}')
    if spec.get("source_note"):
        parts.append(esc(spec["source_note"]))
    return "Источник: " + " · ".join(parts)


def chart_card(spec: dict, problems: list[str] | None = None) -> str:
    errs = schemas.errors(spec, f"charts/{spec.get('type')}") if spec.get("type") in charts.RENDERERS else [
        f"unknown chart type {spec.get('type')!r}"]
    if errs:
        if problems is not None:
            problems.append(f"chart {spec.get('title', '?')}: {errs[0]}")
        return f'<figure class="chart-card"><p class="chart-error">График не построен: {esc(errs[0])}</p></figure>'
    svg_s, tbl, reason = charts.render(spec)
    sub = spec.get("subtitle", "")
    head = (f'<figcaption><p class="chart-title">{esc(spec["title"])}</p>'
            f'<p class="chart-sub">{esc(sub)}</p></figcaption>')
    if svg_s is None:
        body = (f'<p class="fallback-note">График заменён таблицей: {esc(reason)}.</p>'
                f'<div class="table-wrap">{tbl}</div>')
    else:
        body = (f'<div class="chart-scroll">{svg_s}</div><p class="scroll-hint">график шире экрана — листайте вбок →</p>'
                + (f'<p class="unit-line">{esc(spec["unit_line"])}</p>' if spec.get("unit_line") else "")
                + f'<details class="chart-table"><summary>Таблица данных</summary><div class="table-wrap">{tbl}</div>'
                  "</details>")
    return f'<figure class="chart-card">{head}{body}<p class="chart-source">{source_line(spec)}</p></figure>'


def _markdown(base_dir: Path, problems: list[str], chart_fn=None) -> MarkdownIt:
    chart_fn = chart_fn or chart_card
    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    default_fence = md.renderer.rules.get("fence")

    def fence(tokens, idx, options, env):
        tok = tokens[idx]
        if tok.info.strip() != "chart":
            return default_fence(tokens, idx, options, env)
        try:
            directive = yaml.safe_load(tok.content) or {}
            if isinstance(directive.get("data"), str):
                spec = json.loads((base_dir / directive["data"]).read_text(encoding="utf-8"))
            else:
                spec = {k: v for k, v in directive.items()}
            if directive.get("type") and "type" not in spec:
                spec["type"] = directive["type"]
        except (OSError, yaml.YAMLError, json.JSONDecodeError) as exc:
            problems.append(f"chart directive: {exc}")
            return f'<figure class="chart-card"><p class="chart-error">График не построен: {esc(exc)}</p></figure>'
        return chart_fn(spec, problems)

    def table_open(tokens, idx, options, env):
        return '<div class="table-wrap"><table>\n'

    def table_close(tokens, idx, options, env):
        return "</table></div>\n"

    md.renderer.rules["fence"] = fence
    md.renderer.rules["table_open"] = table_open
    md.renderer.rules["table_close"] = table_close
    return md


_RAW_BLOCK = re.compile(r"(<(script|style|pre|code)\b.*?</\2>)", re.S | re.I)


def ref_link(ref: str, cls: str = "") -> str:
    """A link to an evidence id; anything that is not an id is shown as plain escaped text."""
    ref = str(ref)
    attr = f' class="{cls}"' if cls else ""
    return f'<a{attr} href="#{ref.lower()}">{ref}</a>' if re.fullmatch(r"[CSKX][0-9a-f]{4,}", ref) else esc(ref)


def _link_refs(html: str) -> str:
    """[C0001] → a link, except inside script/style/pre/code: a chart's inline JSON must stay valid JSON."""
    def repl(m):
        ids = re.findall(r"[CSK]\d{4,}", m.group(1))
        return '<sup class="ref">' + ", ".join(f'<a href="#{i.lower()}">{i}</a>' for i in ids) + "</sup>"
    parts = _RAW_BLOCK.split(html)
    # split() with two groups yields [text, block, tag, text, block, tag, …]; the bare tag name is dropped
    return "".join(REF_RE.sub(repl, p) if i % 3 == 0 else p if i % 3 == 1 else "" for i, p in enumerate(parts))


def _typograph_html(html: str) -> str:
    out, in_code = [], 0
    for part in re.split(r"(<[^>]+>)", html):
        if part.startswith("<"):
            tag = part[1:].split()[0].strip("/>").lower() if len(part) > 2 else ""
            if tag in ("pre", "code", "svg", "style", "script"):
                in_code += -1 if part.startswith("</") else 1
            out.append(part)
        else:
            out.append(part if in_code or part.lstrip().startswith(("http://", "https://")) else typograph(part))
    return "".join(out)


def render_markdown(text: str, base_dir: Path, problems: list[str], chart_fn=None) -> str:
    html = _markdown(base_dir, problems, chart_fn).render(text)
    return _typograph_html(_link_refs(html))


def _cited(text: str) -> list[str]:
    seen: dict[str, None] = {}
    for m in REF_RE.finditer(text):
        for i in re.findall(r"[CSK]\d{4,}", m.group(1)):
            seen.setdefault(i, None)
    return list(seen)


def appendix(ws: Workspace, ids: list[str]) -> str:
    claims, sources, calcs = ledger.claims(ws), ledger.sources(ws), ledger.calcs(ws)
    claim_ids = [i for i in ids if i.startswith("C") and i in claims]
    src_ids = list(dict.fromkeys([s for c in claim_ids for s in claims[c]["source_ids"]] +
                                 [i for i in ids if i.startswith("S") and i in sources]))
    calc_ids = list(dict.fromkeys([i for i in ids if i.startswith("K") and i in calcs] +
                                  [claims[c]["derived_from"]["calc_id"] for c in claim_ids
                                   if claims[c].get("derived_from") and claims[c]["derived_from"]["calc_id"] in calcs]))
    out = ['<section class="appendix"><h2>Источники и утверждения</h2>']
    if claim_ids:
        out.append("<h3>Утверждения</h3><ol>")
        for cid in claim_ids:
            c = claims[cid]
            refs = ", ".join(f'<a href="#{s.lower()}">{s}</a>' for s in c["source_ids"])
            derived = (f' · расчёт <a href="#{c["derived_from"]["calc_id"].lower()}">{c["derived_from"]["calc_id"]}</a>'
                       if c.get("derived_from") else "")
            note = f' <span class="muted">({esc(c["note"])})</span>' if c.get("note") else ""
            out.append(f'<li id="{cid.lower()}"><span class="id">{cid}</span> · {KIND_RU[c["kind"]]} · уровень '
                       f'{c["evidence_level"]} · уверенность {CONF_RU[c["confidence"]]}'
                       f'{" · ключевое" if c["decision_critical"] else ""}<br>{esc(typograph(c["statement_ru"]))}{note}'
                       f'<br><span class="muted">{"Источники: " + refs if refs else "Без внешнего источника"}{derived}'
                       "</span></li>")
        out.append("</ol>")
    if calc_ids:
        out.append("<h3>Расчёты</h3><ol>")
        for kid in calc_ids:
            k = calcs[kid]
            inputs = ", ".join(k["input_claims"]) or "без ссылок на утверждения"
            out.append(f'<li id="{kid.lower()}"><span class="id">{kid}</span> · {esc(k["name"])} · входы: {esc(inputs)}'
                       f'<br><span class="muted">{esc(k["output_file"])}</span></li>')
        out.append("</ol>")
    if src_ids:
        out.append("<h3>Источники</h3><ol>")
        for sid in src_ids:
            s = sources[sid]
            date = f", {esc(s['published_date'])}" if s.get("published_date") else ""
            link = (f'<a href="{esc(s["url"])}">{esc(s["url"])}</a>' if s["url"].startswith(("http://", "https://"))
                    else esc(s["url"]))
            out.append(f'<li id="{sid.lower()}"><span class="id">{sid}</span> · {esc(s["publisher"])}, '
                       f'«{esc(s["title"])}»{date} · {"первичный" if s["tier"] == "primary" else "вторичный"} · '
                       f'получен {esc(s["retrieved_at"][:10])}<br>{link}</li>')
        out.append("</ol>")
    out.append("</section>")
    return "".join(out)


def rail(ws: Workspace, unit: str, report_text: str, ids: list[str]) -> str:
    claims, sources = ledger.claims(ws), ledger.sources(ws)
    cited = [claims[i] for i in ids if i in claims]
    phase_sources = [s for s in sources.values() if unit in s["phases"]]
    prim = sum(1 for s in phase_sources if s["tier"] == "primary")
    levels = Counter(c["evidence_level"] for c in cited)
    kinds = Counter(c["kind"] for c in cited)
    gaps = len(re.findall(r"\|\s*GAP\s*\|", report_text))
    parts = ['<aside class="rail">',
             f'<section><h3>Доказательства</h3><p>Источников фазы: <span class="num">{len(phase_sources)}</span>, '
             f'первичных <span class="num">{prim}</span></p>'
             f'<p>Утверждений в отчёте: <span class="num">{len(cited)}</span></p>'
             + "".join(f"<p>{KIND_RU[k]}: <span class=\"num\">{n}</span></p>" for k, n in sorted(kinds.items()))
             + "</section>",
             '<section><h3>Уровни доказательств</h3>'
             + "".join(f'<p>Уровень {lv}: <span class="num">{levels.get(lv, 0)}</span></p>' for lv in (5, 4, 3, 2, 1))
             + "</section>",
             f'<section><h3>Пробелы</h3><p>Заданий без ответа (GAP): <span class="num">{gaps}</span></p></section>']
    audit_path = ws.stage_dir(unit) / "audit.json"
    if audit_path.exists():
        a = json.loads(audit_path.read_text(encoding="utf-8"))["summary"]
        parts.append(f'<section><h3>Аудит</h3><p>Проверено утверждений: <span class="num">{a["audited"]}</span></p>'
                     f'<p>Ключевых без подтверждения: <span class="num">{a["unsupported_critical"]}</span></p>'
                     f'<p>Слабых: <span class="num">{a["weak"]}</span></p></section>')
    parts.append('<section><h3>Как читать</h3><p>Ссылки C… ведут к утверждениям, S… — к источникам, K… — к '
                 'расчётам. Уровень доказательства: 5 — деньги, 4 — обязательство, 3 — наблюдаемое поведение, '
                 '2 — прошлое поведение, 1 — мнение.</p></section></aside>')
    return "".join(parts)


def kpi_block(ws: Workspace, unit: str) -> str:
    path = ws.stage_dir(unit) / "data" / "kpi.json"
    if not path.exists():
        return ""
    items = json.loads(path.read_text(encoding="utf-8")).get("items", [])
    tiles = []
    for it in items:
        ref = f'<sup class="ref">{ref_link(it["ref"])}</sup>' if it.get("ref") else ""
        conf = f'<p class="conf">уверенность: {CONF_RU.get(it.get("confidence"), it.get("confidence", ""))}</p>' \
            if it.get("confidence") else ""
        tiles.append(f'<div class="kpi"><p class="label">{esc(it["label"])}</p>'
                     f'<p class="value">{esc(it["value"])}{ref}</p>{conf}</div>')
    return f'<div class="kpis">{"".join(tiles)}</div>'


def render_unit(ws: Workspace, unit: str, problems: list[str]) -> Path | None:
    report_path = ws.stage_dir(unit) / "report.md"
    if not report_path.exists():
        return None
    text = report_path.read_text(encoding="utf-8")
    cfg = ws.config()
    reg = registry.load()
    title = cfg["title"]
    lines = text.splitlines()
    if lines and lines[0].startswith("# "):
        title, text = lines[0][2:].strip(), "\n".join(lines[1:])
    gate_text = (ws.stage_dir(unit) / "gate.md").read_text(encoding="utf-8") if (
        ws.stage_dir(unit) / "gate.md").exists() else ""
    ids = _cited(text + "\n" + gate_text)
    status = "—"
    try:
        status = STATUS_RU.get(state_mod.unit(state_mod.load(ws), unit)["status"], "—")
    except CliError:
        pass
    unit_title = reg.phase(unit)["title_ru"] if unit.startswith("F") else reg.stage(unit)["title_ru"]
    body = render_markdown(text, ws.stage_dir(unit), problems)
    gate_html = ""
    if gate_text:
        gl = gate_text.splitlines()
        gate_body = "\n".join(gl[1:]) if gl and gl[0].startswith("# ") else gate_text
        gate_html = (f'<section class="gate-box"><h2>Ревью ворот</h2>'
                     f'{render_markdown(gate_body, ws.stage_dir(unit), problems)}</section>')
    synthetic = " · вымышленные данные" if cfg.get("synthetic") else ""
    inner = (f'<main class="report"><header class="report-head">'
             f'<p class="kicker">Исследование рынка · {esc(unit)} · {esc(unit_title)}{synthetic}</p>'
             f"<h1>{esc(typograph(title))}</h1>"
             f'<p class="meta"><span>{esc(cfg["title"])}</span><span>{fmt_date(today())}</span>'
             f'<span class="badge">{esc(status)}</span></p></header>'
             f"{kpi_block(ws, unit)}"
             f'<div class="layout"><article class="body">{body}{gate_html}{appendix(ws, ids)}</article>'
             f"{rail(ws, unit, text, ids)}</div>"
             f"<footer>Собрано market-research-os из ledger и расчётов рабочей папки {esc(ws.root.name)}. "
             "Каждое число ссылается на утверждение или расчёт.</footer></main>")
    out = ws.stage_dir(unit) / "report.html"
    out.write_text(page(f"{title} — {cfg['title']}", inner), encoding="utf-8")
    return out


def render_final(ws: Workspace, problems: list[str]) -> Path | None:
    src = ws.root / "final" / "executive-summary.md"
    if not src.exists():
        return None
    text = src.read_text(encoding="utf-8")
    cfg = ws.config()
    lines = text.splitlines()
    title = cfg["title"]
    if lines and lines[0].startswith("# "):
        title, text = lines[0][2:].strip(), "\n".join(lines[1:])
    ids = _cited(text)
    synthetic = " · вымышленные данные" if cfg.get("synthetic") else ""
    inner = (f'<main class="report"><header class="report-head"><p class="kicker">Итог исследования{synthetic}</p>'
             f"<h1>{esc(typograph(title))}</h1><p class=\"meta\"><span>{esc(cfg['title'])}</span>"
             f"<span>{fmt_date(today())}</span></p></header>"
             f'<div class="layout"><article class="body">{render_markdown(text, ws.root / "final", problems)}'
             f"{appendix(ws, ids)}</article>{rail(ws, 'F8', text, ids)}</div></main>")
    out = ws.root / "final" / "executive-summary.html"
    out.write_text(page(f"{title} — {cfg['title']}", inner), encoding="utf-8")
    return out
