"""The research artifact: one growing `research/<slug>/index.html`, rebuilt from disk after every stage.

Layout of a one-page research dashboard: navigation, hero with the market, date and status, the decision (or the latest
conclusion) next to three headline numbers, a stepper of all stages, one section per finished stage (verdict, numbers,
lieflat charts, checkpoint, collapsible full report), the attention block when a human is needed, the evidence list with
CSV export, and the Mindhalla footer.
The page holds no state of its own: decisions live in files (state.json, stages/<unit>/decision.json).
"""

from __future__ import annotations

import csv
import io
import json
import re
from datetime import date
from html import escape
from pathlib import Path

from .. import brand, ledger, registry, schemas
from .. import state as state_mod
from ..clock import today
from ..workspace import Workspace
from . import html as legacy
from . import lieflat
from .fmt import CURRENCY, fmt_date, plural, typograph

SHOWN = ("DONE", "GATE_PENDING", "AWAITING_FIELD_DATA", "BLOCKED", "SKIPPED")
MARK = {"DONE": ("✓", "готово", "done"), "SKIPPED": ("—", "пропущен", "skipped"), "IN_PROGRESS": ("▶", "идёт", "now"),
        "GATE_PENDING": ("⏳", "ждёт решения", "wait"), "AWAITING_FIELD_DATA": ("⏳", "ждёт данных", "wait"),
        "BLOCKED": ("!", "остановлен", "wait"), "PENDING": ("·", "впереди", "next")}
OUTCOME_LABEL = {"advance": "Дальше", "repeat": "Повторить этап", "pivot": "Сменить курс", "stop": "Остановить"}
OUTCOME_RU = {"pass": "пройден", "borderline": "на грани", "fail": "не пройден", "preliminary": "предварительно",
              "not_measured": "не измерялось"}
POINT_RU = {"pass": "пройдена", "borderline": "на грани", "fail": "не пройдена", "preliminary": "предварительно"}
ASSUMED = ("≈", "на допущениях", "done assumed")


def mark(u: dict) -> tuple[str, str, str]:
    if u["status"] == "DONE" and u.get("basis") == "assumptions":
        return ASSUMED
    return MARK.get(u["status"], ("·", u["status"], "next"))


def esc(s) -> str:
    return escape(str(s), quote=True)


# ── data gathering ──

def _section(text: str, heading: str) -> str:
    m = re.search(rf"^{re.escape(heading)}\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1).strip() if m else ""


def fallback_summary(text: str, unit: str) -> dict:
    """When summary.json is missing: first paragraph of «Вывод», first three rows of «Ключевые числа»."""
    verdict = next((p.strip() for p in _section(text, "## Вывод").split("\n\n") if p.strip()), "")
    nums = []
    for line in _section(text, "## Ключевые числа").splitlines():
        line = line.strip()
        cells = [c.strip() for c in line.strip("|").split("|")] if line.startswith("|") else []
        # «- Подпись — 78,6 % [C…]» or «- Подпись: 12, из них … [C…]»; the value must start with a number
        bullet = (re.match(r"^[-*]\s+(.+?)\s+—\s+([−+-]?\d.*)$", line)
                  or re.match(r"^[-*]\s+([^:—]+?):\s+([−+-]?\d.*)$", line))
        if len(cells) >= 3 and cells[0] and not set(cells[0]) <= set("-: ") and cells[0] != "Показатель":
            ref = (re.findall(r"[CK]\d{4,}", cells[2]) or [""])[0]
            nums.append({"value": cells[1], "label_ru": cells[0], "ref": ref})
        elif bullet:
            rest = bullet.group(2)
            ref = (re.findall(r"[CK]\d{4,}", rest) or [""])[0]
            value = re.split(r"\s*\[|;|,\s|\s\(", rest, maxsplit=1)[0].strip().rstrip(".")
            if value and len(value) <= 24:
                nums.append({"value": value, "label_ru": bullet.group(1), "ref": ref})
        if len(nums) == 3:
            break
    return {"unit": unit, "verdict_ru": verdict, "headline_numbers": nums, "next_ru": "", "attention": "none",
            "fallback": True}


def as_of(st: dict) -> date:
    """The date of the research's last change, so re-rendering unchanged data gives the same file."""
    stamps = [st.get("last_update")] + [e.get("at") for e in st.get("events") or []]
    stamps = [s for s in stamps if isinstance(s, str) and len(s) >= 10]
    try:
        return date.fromisoformat(max(stamps)[:10]) if stamps else today()
    except ValueError:
        return today()


def summary(ws: Workspace, unit: str, report_text: str) -> dict:
    path = ws.stage_dir(unit) / "summary.json"
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if not schemas.errors(data, "phase-summary"):
                return data
        except json.JSONDecodeError:
            pass
    return fallback_summary(report_text, unit)


def chart_specs(ws: Workspace, unit: str) -> list[dict]:
    specs = []
    for path in sorted((ws.stage_dir(unit) / "data").glob("*.json")):
        if path.name.startswith("calc-"):
            continue
        try:
            spec = json.loads(path.read_text(encoding="utf-8"))
            lieflat.validate(spec)
        except (json.JSONDecodeError, lieflat.ChartSpecError):
            continue
        specs.append(spec)
    head = [s for s in specs if s.get("headline")]
    return head or specs[:2]


def gate_rows(ws: Workspace, unit: str) -> tuple[list[dict], str | None]:
    calcs = [k for k in ledger.calcs(ws).values() if k["name"] == "gate_check" and k["phase"] == unit]
    if not calcs:
        return [], None
    res = calcs[-1]["result"]
    ths = {t["metric"]: t for t in (calcs[-1].get("inputs") or {}).get("thresholds", [])}
    rows = [{**r, "label": ths.get(r["metric"], {}).get("label_ru") or metric_label(r["metric"]),
             "unit": ths.get(r["metric"], {}).get("unit")} for r in res.get("criteria", [])]
    return rows, res.get("outcome")


def metric_label(metric: str) -> str:
    labels = _metric_labels()
    return labels.get(metric) or metric.replace("_", " ")


_LABELS: dict | None = None


def _metric_labels() -> dict:
    global _LABELS
    if _LABELS is None:
        import yaml

        from ..paths import registry_dir
        path = registry_dir() / "metric-labels.yaml"
        _LABELS = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("labels", {}) if path.exists() else {}
    return _LABELS


def _strip_title(text: str) -> tuple[str, str]:
    lines = text.splitlines()
    if lines and lines[0].startswith("# "):
        return lines[0][2:].strip(), "\n".join(lines[1:])
    return "", text


# ── pieces ──

def stepper(st: dict, reg) -> str:
    items = []
    for n, u in enumerate(st["units"], 1):
        icon, word, cls = mark(u)
        name = registry.public_name(u["id"], reg)
        items.append(f'<li class="{cls}"><a href="#{u["id"].lower()}"><span class="ix" aria-hidden="true">{icon}</span>'
                     f'<span class="nm">{esc(name)}</span><span class="cd">{n} · {word}</span></a></li>')
    return f'<ol class="stepper" aria-label="Этапы исследования">{"".join(items)}</ol>'


def attention(st: dict, ws: Workspace, reg, slug: str) -> tuple[str, str]:
    """(one-line status text, block html) for the unit that waits for a human, if any."""
    for u in st["units"]:
        if u["status"] == "GATE_PENDING":
            gate = reg.phase(u["id"])["gate"] if u["id"].startswith("F") else {"outcomes": list(OUTCOME_LABEL)}
            rows, outcome = gate_rows(ws, u["id"])
            table = gate_table(rows, outcome)
            buttons = "".join(f'<button type="button" class="btn{" primary" if o == "advance" else ""}" '
                              f'data-decision="{o}" data-unit="{u["id"]}">{OUTCOME_LABEL.get(o, o)}</button>'
                              for o in gate.get("outcomes", OUTCOME_LABEL))
            q = gate.get("question_ru", "")
            name = gate.get("public_name_ru", "Контрольная точка")
            block = (f'<div class="attn" data-unit="{u["id"]}" data-slug="{esc(slug)}"><p class="k">Нужно ваше решение</p>'
                     f'<h3>{esc(name)}: {esc(q)}</h3>{table}'
                     f'<label class="note">Комментарий к решению, если нужен'
                     f'<textarea rows="2" data-note></textarea></label><div class="btns">{buttons}</div>'
                     f'<p class="fallback">Открыли файл двойным щелчком? Тогда кнопка скопирует команду, вставьте её в Claude '
                     f'Code: <code data-cmd>/research-gate {esc(slug)} {u["id"]} advance</code></p>'
                     f'<p class="toast" role="status" aria-live="polite"></p></div>')
            return f"нужно решение на контрольной точке {u['id'][1:]}", block_wrap(u["id"], block)
        if u["status"] == "AWAITING_FIELD_DATA":
            human = reg.phase(u["id"])["human_ru"] if u["id"].startswith("F") else "Проведите полевую работу."
            block = (f'<div class="attn" data-unit="{u["id"]}" data-slug="{esc(slug)}"><p class="k">Ждём полевые данные</p>'
                     f'<h3>{esc(human)}</h3><ol class="todo"><li>Материалы для работы: <code>field/kits/</code>.</li>'
                     f'<li>Записи и выгрузки: <code>research/{esc(slug)}/field/inbox/</code> (только коды респондентов, '
                     f'без имён и телефонов).</li><li>Затем: <code>/research-ingest {esc(slug)} {u["id"]}</code>.</li></ol>'
                     f'<div class="btns"><button type="button" class="btn primary" data-decision="field-ready" '
                     f'data-unit="{u["id"]}">Данные загружены — продолжить</button></div>'
                     f'<div class="alt"><p class="k2">Нет возможности выйти в поле?</p>'
                     f'<p>Агент может смоделировать этап на допущениях: возьмёт открытые данные прошлых этапов, '
                     f'запишет каждое число как гипотезу и отметит этап «на допущениях». Контрольная точка такого '
                     f'этапа будет только предварительной. Или этап можно пропустить.</p>'
                     f'<div class="btns"><button type="button" class="btn" data-decision="assume" '
                     f'data-unit="{u["id"]}">Смоделировать на допущениях</button>'
                     f'<button type="button" class="btn ghost" data-decision="skip" '
                     f'data-unit="{u["id"]}">Пропустить этап</button></div></div>'
                     f'<p class="fallback">Открыли файл двойным щелчком? Тогда кнопка скопирует команду для Claude Code: '
                     f'<code data-cmd>/research-ingest {esc(slug)} {u["id"]}</code></p>'
                     f'<p class="toast" role="status" aria-live="polite"></p></div>')
            return "нужны полевые данные", block_wrap(u["id"], block)
        if u["status"] == "BLOCKED":
            block = (f'<div class="attn"><p class="k">Этап остановлен</p><h3>{esc(u["note"] or "Нужна помощь")}</h3>'
                     f'<p class="fallback">Напишите агенту в Claude Code, что делать дальше.</p></div>')
            return "этап остановлен", block_wrap(u["id"], block)
    return NO_ATTENTION, ""


def block_wrap(unit: str, block: str) -> str:
    return f'<!--attn:{unit}-->{block}'


def gate_table(rows: list[dict], outcome: str | None) -> str:
    if not rows:
        return ""
    body = []
    for r in rows:
        ref = f' {legacy.ref_link(r["ref"], "ref")}' if r.get("ref") else ""
        unit = r.get("unit")
        body.append(f'<tr><td>{esc(r.get("label") or r["metric"])}</td>'
                    f'<td>{OPS_RU.get(r["op"], esc(r["op"]))}{esc(_num(r["threshold"], unit))}</td>'
                    f'<td>{esc(_num(r.get("value"), unit)) if r.get("value") is not None else "—"}{ref}</td>'
                    f'<td><span class="ok {r["outcome"]}">{OUTCOME_RU.get(r["outcome"], r["outcome"])}</span></td></tr>')
    return (f'<div class="tscroll"><table class="t"><thead><tr><th>Что проверяли</th><th>Нужно</th><th>Получили</th><th>Итог</th>'
            f'</tr></thead><tbody>{"".join(body)}</tbody></table></div>')


def gate_block(reg, uid: str, rows: list[dict], outcome: str | None) -> str:
    """The checkpoint of a finished stage: its plain question, the computed outcome and the threshold table."""
    if outcome is None:
        return ""
    gate = reg.phase(uid)["gate"] if uid in registry.PHASE_IDS else {}
    q = gate.get("question_ru", "")
    name = gate.get("public_name_ru", "Контрольная точка")
    chip = f'<span class="ok {outcome}">{POINT_RU.get(outcome, outcome)}</span>'
    kind = "" if rows else '<p class="gate-note">Здесь нет числового порога: критерий качественный.</p>'
    return (f'<div class="gate"><div class="gate-top"><h3>{esc(name)}</h3>{chip}</div>'
            f'<p class="gate-q">{esc(q)}</p>{gate_table(rows, outcome)}{kind}</div>')


OPS_RU = {">=": "≥\u00a0", "<=": "≤\u00a0", ">": ">\u00a0", "<": "<\u00a0", "==": "=\u00a0"}


def _num(v, unit: str | None = None) -> str:
    if v is None:
        return "—"
    v = float(v)
    if unit == "share":
        x = round(v * 100, 1)
        return typograph(f"{x:.1f}".rstrip("0").rstrip(".").replace(".", ",") + " %")
    if unit == "RUB":
        return _num(v) + "\u00a0₽"
    if abs(v) >= 1e9:
        return typograph(f"{v / 1e9:.2f}".rstrip("0").rstrip(".").replace(".", ",") + " млрд")
    if abs(v) >= 1e6:
        return typograph(f"{v / 1e6:.2f}".rstrip("0").rstrip(".").replace(".", ",") + " млн")
    if v.is_integer():
        return typograph(f"{int(v):,}".replace(",", " "))
    return f"{v:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def stage_section(ws: Workspace, unit: dict, n: int, reg, theme: str, problems: list[str], attn: str) -> tuple[str, list]:
    uid = unit["id"]
    path = ws.stage_dir(uid) / "report.md"
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    title, body_text = _strip_title(text)
    summ = summary(ws, uid, text)
    name = registry.public_name(uid, reg)
    tagline = reg.phase(uid)["tagline_ru"] if uid in registry.PHASE_IDS else ""
    icon, word, cls = mark(unit)
    head = (f'<div class="shead"><div class="lab"><b>Этап {n}</b><span>{icon} {word}</span></div>'
            f'<div class="body"><h2>{esc(name)}</h2><p class="tag">{esc(tagline)}</p></div></div>')
    if unit["status"] == "SKIPPED":
        benefit = reg.phase(uid).get("benefit_ru", "") if uid in registry.PHASE_IDS else ""
        why = (unit.get("note") or "").removeprefix("пропущен: ").removeprefix("пропущен по решению человека")
        html = (f'<section class="stage {cls}" id="{uid.lower()}"><div class="wrap">{head}'
                f'<div class="skipnote"><p><b>Этап пропущен{": " + esc(typograph(why)) if why.strip() else ""}.</b></p>'
                f'{f"<p>Что он дал бы: {esc(typograph(benefit))}</p>" if benefit else ""}'
                f'<p>Следующие этапы опираются на допущения там, где нужны были бы его данные.</p></div>'
                f'</div></section>')
        return html, []
    nums = "".join(f'<div class="tile"><div class="v">{esc(typograph(h["value"]))}</div>'
                   f'<div class="d">{esc(typograph(h["label_ru"]))}'
                   + (f' {legacy.ref_link(h["ref"], "ref")}' if h.get("ref") else "")
                   + "</div></div>" for h in summ["headline_numbers"])
    specs = chart_specs(ws, uid)
    charts = "".join(f'<div class="card">{legacy._link_refs(lieflat.embed(s, theme, f"{uid.lower()}-c{i}"))}</div>'
                     for i, s in enumerate(specs))

    def chart_fn(spec, probs):
        try:
            return f'<div class="card inline">{lieflat.embed(spec, theme, "")}</div>'
        except lieflat.ChartSpecError as exc:
            probs.append(f"{uid} chart: {exc}")
            return f'<p class="chart-error">График не построен: {esc(exc)}</p>'

    full = legacy.render_markdown(body_text, ws.stage_dir(uid), problems, chart_fn) if text else \
        "<p>Отчёт этапа ещё не написан.</p>"
    gate_path = ws.stage_dir(uid) / "gate.md"
    gate_html = ""
    if gate_path.exists():
        _, gbody = _strip_title(gate_path.read_text(encoding="utf-8"))
        gate_html = (f'<h3 class="gate-h">Протокол контрольной точки</h3>'
                     f'{legacy.render_markdown(gbody, ws.stage_dir(uid), problems)}')
    rows, outcome = gate_rows(ws, uid)
    audit = ""
    apath = ws.stage_dir(uid) / "audit.json"
    if apath.exists():
        audit = audit_line(json.loads(apath.read_text(encoding="utf-8")).get("summary", {}))
    verdict = summ["verdict_ru"] or "Вывод этапа ещё не сформулирован."
    say = f'<p class="verdict">{legacy._link_refs(esc(typograph(verdict)))}</p>'
    basis = ""
    if unit.get("basis") == "assumptions":
        basis = ('<p class="basis"><b>Этап на допущениях.</b> С людьми не говорили: агент опирался на открытые данные '
                 'и записал каждое число как гипотезу. Проверьте их в поле, прежде чем вкладывать деньги.</p>')
    nxt = f'<p class="next"><b>Дальше.</b> {esc(typograph(summ["next_ru"]))}</p>' if summ.get("next_ru") else ""
    html = (f'<section class="stage {cls}" id="{uid.lower()}"><div class="wrap">{head}{basis}'
            f'{figures(say, nums, charts, len(specs))}'
            f'{gate_block(reg, uid, rows, outcome) if unit["status"] != "GATE_PENDING" else ""}{audit}{nxt}'
            f'{attn}'
            f'<details class="more"><summary><span class="cl">Полный отчёт этапа</span>'
            f'<span class="op">Свернуть отчёт</span><span class="ic">+</span></summary>'
            f'<div class="mb report">{f"<h3>{esc(typograph(title))}</h3>" if title else ""}{full}{gate_html}</div>'
            f'</details></div></section>')
    return html, legacy._cited(text)


def audit_line(a: dict) -> str:
    n, bad, weak = a.get("audited", 0), a.get("unsupported_critical", 0), a.get("weak", 0)
    found = ("Всё подтвердилось." if not bad and not weak else
             f"Ключевых без подтверждения: {bad}, слабых: {weak}.")
    return (f'<p class="audit"><b>Независимая проверка.</b> Аудитор перечитал {n} '
            f'{plural(n, "утверждение", "утверждения", "утверждений")} по сохранённым страницам. {found}</p>')


def figures(verdict: str, nums: str, charts: str, n_charts: int) -> str:
    """Verdict, numbers and charts of a stage. One chart stands beside the verdict and the numbers, so no column is
    left half empty; several charts go under them in a grid."""
    if n_charts == 1:
        stack = f'<div class="tiles stack">{nums}</div>' if nums else ""
        return f'<div class="duo"><div class="say">{verdict}{stack}</div>{charts}</div>'
    return (f'{verdict}{f"<div class=tiles>{nums}</div>" if nums else ""}'
            f'{f"<div class=grid>{charts}</div>" if charts else ""}')


def lead_block(label: str, verdict: str, link: str, numbers: list[dict]) -> str:
    """The first thing a reader needs: the decision (or the latest conclusion) and the three numbers behind it."""
    nums = "".join(f'<li><span class="big">{esc(typograph(h["value"]))}</span><span class="t">'
                   f'{esc(typograph(h["label_ru"]))}</span></li>' for h in numbers[:3])
    say = (f'<div class="lead-say"><p class="k">{esc(label)}</p>'
           f'<p class="q">{legacy._link_refs(esc(typograph(verdict)))}</p>{link}</div>') if verdict else ""
    if not say and not nums:
        return ""
    return (f'<section class="lead" aria-label="{esc(label)}"><div class="wrap">{say}'
            f'{f"<ul class=lead-nums>{nums}</ul>" if nums else ""}</div></section>')


CSV_HEAD = ["id", "stage", "kind", "evidence_level", "confidence", "statement", "value", "unit", "year", "geo", "quote", "url"]


def claims_csv(claims: dict, sources: dict) -> str:
    """Active claims for a spreadsheet. A leading =, +, - or @ is quoted: a page we cite must not become a formula."""
    def cell(v) -> str:
        s = "" if v is None else str(v)
        return "'" + s if s[:1] in "=+-@\t\r" and not isinstance(v, int | float) else s

    buf = io.StringIO()
    out = csv.writer(buf)
    out.writerow(CSV_HEAD)
    for c in claims.values():
        if c["status"] != "active":
            continue
        q = c["quotes"][0] if c["quotes"] else {}
        url = sources.get(q.get("source_id"), {}).get("url", "")
        out.writerow([cell(v) for v in (c["id"], c["phase"], c["kind"], c["evidence_level"], c["confidence"],
                                        c["statement_ru"], c["value"], c["unit"], c["year"], c["geo"],
                                        q.get("text", ""), url)])
    return buf.getvalue()


# ── page ──

CSS = """
:root{--pad:clamp(16px,3.4vw,48px);--r:28px;--r2:20px;--ease:cubic-bezier(.2,0,0,1);
--lift:0 0 0 1px rgb(0 0 0/.05),0 1px 2px -1px rgb(0 0 0/.06),0 2px 6px rgb(0 0 0/.04)}
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth;scroll-padding-top:72px;-webkit-text-size-adjust:100%;background:var(--bg)}
body{background:var(--bg);color:var(--txt);font-family:'Onest',system-ui,sans-serif;-webkit-font-smoothing:antialiased;
font-variant-numeric:tabular-nums lining-nums;line-height:1.5}
p,li{text-wrap:pretty}
a{color:var(--hero);text-underline-offset:.18em;text-decoration-thickness:1px}
:focus-visible{outline:2px solid var(--hero);outline-offset:3px;border-radius:4px}
.wrap{max-width:1280px;margin:0 auto;padding:0 var(--pad)}
main{overflow-wrap:anywhere}
.mb a,.appendix a{overflow-wrap:anywhere;word-break:break-word}
/* navigation */
.nav{position:sticky;top:0;z-index:20;background:color-mix(in srgb,var(--bg) 90%,transparent);backdrop-filter:blur(12px);
-webkit-backdrop-filter:blur(12px);border-bottom:1px solid var(--grid)}
.nav .wrap{display:flex;align-items:center;height:56px;gap:28px}
.brand{flex:0 1 auto;max-width:34%;font-weight:600;font-size:15px;letter-spacing:-.01em;white-space:nowrap;overflow:hidden;
text-overflow:ellipsis}
.brand span{display:none}
.nav ul{flex:1 1 0;min-width:0;display:flex;gap:4px;list-style:none;overflow-x:auto;scrollbar-width:none;
-webkit-mask-image:linear-gradient(90deg,transparent 0,#000 16px,#000 calc(100% - 48px),transparent);
mask-image:linear-gradient(90deg,transparent 0,#000 16px,#000 calc(100% - 48px),transparent);padding:0 40px 0 12px}
.nav ul::-webkit-scrollbar{display:none}
.nav a{display:flex;align-items:center;height:40px;padding:0 10px;border-radius:999px;font-size:14px;color:var(--mut);
text-decoration:none;white-space:nowrap;transition:color .15s var(--ease),background-color .15s var(--ease)}
.nav a:hover{color:var(--txt)}
.nav a[aria-current]{color:var(--txt);background:var(--surface)}
/* hero */
.hero{padding:clamp(32px,4.5vw,64px) 0 clamp(24px,2.6vw,36px)}
.hero .meta{display:flex;flex-wrap:wrap;gap:4px 20px;font-size:14px;color:var(--mut)}
.hero .meta .synthetic{color:var(--hero);font-weight:600}
.hero h1{margin-top:clamp(20px,2.6vw,36px);font-weight:500;font-size:clamp(34px,5vw,76px);line-height:1;
letter-spacing:-.045em;text-wrap:balance;max-width:20ch}
.hero .status{margin-top:20px;display:flex;align-items:baseline;gap:10px;font-size:16px;color:var(--lab)}
.hero .status .dot{flex:0 0 auto;width:9px;height:9px;border-radius:50%;background:var(--data)}
.hero .status.wait{color:var(--hero);font-weight:600}
.hero .status.wait .dot{background:var(--hero);box-shadow:0 0 0 4px var(--pale)}
/* the decision and its three numbers */
.lead .wrap{display:grid;grid-template-columns:minmax(0,7fr) minmax(0,5fr);gap:12px}
.lead-say{border-radius:var(--r);padding:clamp(22px,2.8vw,40px);color:#fff;display:flex;flex-direction:column;
background:radial-gradient(90% 90% at 100% 0%,color-mix(in srgb,var(--data) 42%,transparent) 0%,transparent 62%),var(--ink)}
.lead-say .k{font-size:14px;color:color-mix(in srgb,#fff 72%,transparent)}
.lead-say .q{margin:14px 0 24px;font-size:clamp(20px,2vw,28px);font-weight:500;line-height:1.3;letter-spacing:-.02em}
.lead-say .ref{font-size:.5em;letter-spacing:0;color:color-mix(in srgb,#fff 66%,transparent)}
.more-link{margin-top:auto;align-self:flex-start;display:inline-flex;align-items:center;min-height:40px;color:#fff;font-size:15px;
text-decoration-color:color-mix(in srgb,#fff 45%,transparent);transition:text-decoration-color .15s var(--ease)}
.more-link:hover{text-decoration-color:#fff}
.lead-nums{list-style:none;display:grid;grid-auto-rows:1fr;gap:12px}
.lead-nums li{display:flex;flex-direction:column;justify-content:center;gap:4px;border-radius:var(--r);background:var(--pale);
padding:clamp(16px,1.6vw,22px) clamp(20px,2vw,28px)}
.lead-nums .big{font-size:clamp(28px,2.7vw,40px);font-weight:500;letter-spacing:-.04em;line-height:1.05}
.lead-nums .t{font-size:15px;line-height:1.35;color:var(--lab)}
/* path */
.path{padding:clamp(28px,3vw,44px) 0 clamp(40px,4.5vw,64px)}
.stepper{list-style:none;display:grid;grid-template-columns:repeat(auto-fit,minmax(104px,1fr));gap:20px 8px}
.stepper li{border-top:3px solid var(--grid)}
.stepper li.done{border-top-color:var(--data)}
.stepper li.now,.stepper li.wait{border-top-color:var(--hero)}
.stepper li.skipped{border-top-style:dashed;border-top-color:var(--faint)}
.stepper li.skipped .ix,.stepper li.skipped .nm{color:var(--mut)}
.stepper li.assumed{border-top-style:dashed;border-top-color:var(--data)}
.stepper a{display:flex;flex-direction:column;gap:4px;padding:10px 4px 6px 0;text-decoration:none;color:var(--txt)}
.stepper a:hover .nm{text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:.18em}
.stepper .ix{display:none}
.stepper .nm{font-size:14px;font-weight:500;line-height:1.25;text-wrap:balance}
.stepper .cd{font-size:13px;color:var(--mut)}
.stepper li.wait .cd{color:var(--hero);font-weight:600}
.counters{margin-top:24px;display:flex;flex-wrap:wrap;gap:4px 24px;font-size:14px;color:var(--mut)}
.counters b{color:var(--txt);font-weight:600}
/* stages */
.stage{padding:clamp(44px,5vw,76px) 0;border-top:1px solid var(--grid)}
.stage.wait{background:color-mix(in srgb,var(--pale) 45%,var(--bg))}
.shead{display:grid;grid-template-columns:minmax(0,1fr);gap:10px}
.shead .lab{display:flex;gap:12px;font-size:14px}
.shead .lab b{font-weight:600}
.shead .lab span{color:var(--mut)}
.shead h2{font-weight:500;font-size:clamp(30px,3.6vw,54px);line-height:1.02;letter-spacing:-.04em;text-wrap:balance}
.shead .tag{margin-top:10px;font-size:clamp(16px,1.3vw,19px);color:var(--mut);max-width:60ch}
.verdict{margin-top:clamp(20px,2.2vw,30px);max-width:66ch;font-size:clamp(17px,1.5vw,21px);line-height:1.45;letter-spacing:-.01em}
.duo{margin-top:clamp(20px,2.2vw,30px);display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:clamp(20px,2.6vw,40px);
align-items:start}
.duo .say{display:flex;flex-direction:column;gap:20px}
.duo .verdict{margin-top:0}
.tiles{margin-top:24px;display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}
.tiles.stack{margin-top:0;grid-template-columns:1fr}
.tile{border-radius:var(--r2);background:var(--surface);padding:clamp(14px,1.4vw,20px) clamp(16px,1.6vw,22px)}
.tile .v{font-size:clamp(24px,2.2vw,34px);font-weight:500;letter-spacing:-.035em;line-height:1.1}
.tile .d{margin-top:4px;font-size:14px;color:var(--mut)}
.grid{margin-top:12px;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;align-items:stretch}
.card{border-radius:var(--r2);background:var(--card);box-shadow:var(--lift);padding:clamp(16px,1.8vw,26px);min-width:0}
.card.inline{margin:16px 0}
.ref{font-size:.68em;font-weight:400;letter-spacing:0;color:var(--hero);text-decoration:none;vertical-align:super;margin-left:2px;line-height:0}
.ref:hover{text-decoration:underline}
sup.ref a{color:inherit;text-decoration:none}
.basis{margin-top:20px;max-width:72ch;font-size:15px;color:var(--lab);background:var(--surface);border-radius:var(--r2);
padding:14px 20px}
.basis b{color:var(--txt)}
.skipnote{margin-top:18px;max-width:66ch;font-size:16px;color:var(--lab);display:flex;flex-direction:column;gap:6px}
.stage.skipped{padding:clamp(32px,3.6vw,52px) 0}
.stage.skipped h2{color:var(--mut)}
/* checkpoint */
.gate{margin-top:clamp(28px,3vw,44px)}
.gate-top{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px}
.gate h3{font-size:19px;font-weight:600;letter-spacing:-.015em}
.gate-q{margin-top:4px;font-size:16px;color:var(--lab);max-width:66ch}
.gate-note{margin-top:8px;font-size:14px;color:var(--mut)}
p.audit,p.next{margin-top:14px;font-size:15px;color:var(--lab);max-width:72ch}
.audit b,.next b{color:var(--txt);font-weight:600}
table.t,.report table{width:100%;border-collapse:collapse;font-size:15px;margin-top:14px}
table.t th,.report th{font-size:13px;font-weight:500;color:var(--mut);text-align:left;padding:0 16px 8px 0;border-bottom:1px solid var(--faint)}
table.t td,.report td{padding:10px 16px 10px 0;border-bottom:1px solid var(--grid);vertical-align:top}
.tscroll,.report .table-wrap{overflow-x:auto}
table.t th,table.t td:not(:first-child){white-space:nowrap;overflow-wrap:normal}
table.t td:first-child{min-width:14em;width:46%}
.ok{display:inline-block;font-size:13px;font-weight:600;line-height:1.3;border-radius:999px;padding:3px 10px;background:var(--pale);color:var(--hero)}
.ok.pass{background:color-mix(in srgb,var(--data) 16%,var(--bg));color:var(--hero)}
.ok.fail{background:var(--ink);color:var(--bg)}
.ok.not_measured{background:var(--surface);color:var(--mut)}
.ok.preliminary{background:var(--surface);color:var(--lab)}
/* buttons */
.btn,details.more>summary{font:inherit;font-size:15px;font-weight:500;min-height:44px;padding:0 20px;border-radius:999px;
border:1px solid color-mix(in srgb,var(--txt) 28%,transparent);background:transparent;color:var(--txt);cursor:pointer;user-select:none;
display:inline-flex;align-items:center;gap:10px;
transition:scale .15s var(--ease),background-color .15s var(--ease),border-color .15s var(--ease),color .15s var(--ease)}
.btn:hover,details.more>summary:hover{border-color:var(--txt);background:color-mix(in srgb,var(--txt) 5%,transparent)}
.btn:active,details.more>summary:active{scale:.96}
.btn:focus-visible,details.more>summary:focus-visible{border-radius:999px}
.btn.primary{background:var(--hero);border-color:var(--hero);color:#fff}
.btn.primary:hover{background:color-mix(in srgb,var(--hero) 88%,#000);border-color:transparent}
.btn.ghost{border-color:transparent;color:var(--mut)}
.btn[disabled]{opacity:.5;cursor:default;scale:1}
details.more{margin-top:24px}
details.more>summary{list-style:none;padding-right:16px}
details.more>summary::-webkit-details-marker{display:none}
details.more>summary .ic{width:14px;height:14px;position:relative;font-size:0;transition:rotate .2s var(--ease)}
details.more>summary .ic::before,details.more>summary .ic::after{content:'';position:absolute;left:1px;top:6.25px;width:12px;height:1.5px;
background:currentColor;border-radius:1px}
details.more>summary .ic::after{rotate:90deg}
details.more[open]>summary .ic{rotate:45deg}
details.more>summary .op{display:none}
details.more[open]>summary .op{display:inline}
details.more[open]>summary .cl{display:none}
.mb{padding-top:20px;max-width:76ch;font-size:16px;line-height:1.6;color:var(--lab)}
.mb h2{font-size:22px;font-weight:600;letter-spacing:-.02em;line-height:1.25;margin:32px 0 8px;color:var(--txt);text-wrap:balance}
.mb h3{font-size:18px;font-weight:600;letter-spacing:-.01em;margin:22px 0 6px;color:var(--txt);text-wrap:balance}
.mb p,.mb ul,.mb ol{margin-top:10px}
.mb ul,.mb ol{padding-left:22px}
.mb li{margin-top:4px}
.gate-h{margin-top:36px!important;padding-top:22px;border-top:1px solid var(--grid)}
/* a human is needed */
.attn{margin-top:28px;border-radius:var(--r);padding:clamp(20px,2.4vw,32px);background:var(--card);
box-shadow:0 0 0 2px var(--hero),0 12px 32px -12px color-mix(in srgb,var(--hero) 30%,transparent)}
.attn .k{font-size:15px;font-weight:600;color:var(--hero)}
.attn h3{margin-top:6px;font-size:clamp(20px,1.9vw,28px);font-weight:500;letter-spacing:-.025em;line-height:1.2;text-wrap:balance;max-width:40ch}
.attn .note{display:flex;flex-direction:column;gap:6px;margin-top:20px;font-size:14px;color:var(--mut);max-width:72ch}
.attn textarea{font:inherit;font-size:16px;line-height:1.45;border:1px solid var(--faint);border-radius:12px;padding:10px 14px;
resize:vertical;background:var(--card);color:var(--txt)}
.btns{margin-top:16px;display:flex;flex-wrap:wrap;gap:10px}
.attn .fallback{margin-top:16px;font-size:14px;color:var(--mut)}
.attn code{font-size:13px;background:var(--surface);padding:2px 6px;border-radius:6px}
.attn .todo{margin-top:12px;padding-left:22px;font-size:16px;display:flex;flex-direction:column;gap:6px}
.attn .toast{margin-top:12px;font-size:15px;color:var(--hero);font-weight:600;min-height:1.5em}
.attn .toast:empty{margin:0;min-height:0}
.attn .alt{margin-top:24px;padding-top:20px;border-top:1px solid var(--grid);font-size:15px;color:var(--lab);max-width:76ch}
.attn .alt .k2{font-weight:600;color:var(--txt);margin-bottom:4px}
.served .attn .fallback{display:none}
/* evidence, footer */
.empty{padding:clamp(40px,5vw,72px) 0;font-size:17px;color:var(--lab)}
.appendix{padding:clamp(36px,4.5vw,64px) 0;border-top:1px solid var(--grid)}
.appendix details.more{margin-top:0}
.appendix .mb{max-width:88ch}
.appendix .mb li{margin-top:10px;font-size:14px;line-height:1.5}
.appendix .mb li:target{background:var(--pale);box-shadow:0 0 0 8px var(--pale);border-radius:4px}
.appendix .id{font-weight:600;color:var(--txt)}
.export{margin-top:12px;display:flex;flex-wrap:wrap;gap:10px}
.muted{color:var(--mut)}
footer.brand{display:block;max-width:1280px;margin:0 auto;border-top:1px solid var(--grid);padding:24px var(--pad) 44px;
font-size:14px;font-weight:400;letter-spacing:0;color:var(--mut)}
.flash{position:fixed;left:50%;bottom:24px;translate:-50% 8px;background:var(--ink);color:var(--bg);
padding:12px 20px;border-radius:999px;font-size:15px;z-index:40;opacity:0;pointer-events:none;
transition:opacity .2s var(--ease),translate .2s var(--ease)}
.flash.on{opacity:1;translate:-50% 0}
@media(max-width:1000px){.grid,.duo,.lead .wrap{grid-template-columns:minmax(0,1fr)}
.lead-nums{grid-template-columns:repeat(auto-fit,minmax(200px,1fr))}}
@media(max-width:720px){.brand{display:none}.nav .wrap{padding:0}.nav ul{padding:0 40px 0 12px}
.stepper{grid-template-columns:minmax(0,1fr);gap:0}.stepper li{border-top:0;border-left:3px solid var(--grid)}
.stepper li.done{border-left-color:var(--data)}.stepper li.now,.stepper li.wait{border-left-color:var(--hero)}
.stepper li.assumed,.stepper li.skipped{border-left-style:dashed}.stepper li.assumed{border-left-color:var(--data)}
.stepper a{flex-direction:row;align-items:center;justify-content:space-between;gap:16px;min-height:44px;padding:6px 0 6px 14px}
.stepper .cd{white-space:nowrap}table.t{font-size:14px}table.t th,table.t td{padding-right:10px}
table.t td:first-child{min-width:7.5em;width:auto;hyphens:auto}.ok{font-size:12px;padding:3px 8px}.btns .btn{flex:1 1 100%;justify-content:center}}
@media print{.nav,.btns,.attn .note,.flash,.export,.more-link{display:none}details.more>summary{display:none}
details.more>.mb{display:block}.card,.tile,.lead-say,.lead-nums li,.gate{break-inside:avoid}h2,h3{break-after:avoid}
*{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}*{transition-duration:.01ms!important}}
"""

PAGE_JS = """
(function(){
  function flash(msg){var f=document.querySelector('.flash');if(!f)return;f.textContent=msg;f.classList.add('on');
    setTimeout(function(){f.classList.remove('on')},3500)}
  function command(box,decision,note){var slug=box.getAttribute('data-slug'),unit=box.getAttribute('data-unit');
    if(decision==='field-ready')return '/research-ingest '+slug+' '+unit;
    return '/research-gate '+slug+' '+unit+' '+decision+(note?' "'+note.replace(/"/g,"'")+'"':'')}
  document.querySelectorAll('.attn [data-decision]').forEach(function(btn){
    btn.addEventListener('click',function(){
      var box=btn.closest('.attn'),noteEl=box.querySelector('[data-note]'),note=noteEl?noteEl.value.trim():'';
      var decision=btn.getAttribute('data-decision'),toast=box.querySelector('.toast');
      if(window.MROS_SERVED&&window.mrosDecide){window.mrosDecide(box,decision,note,toast);return}
      var cmd=command(box,decision,note),code=box.querySelector('[data-cmd]');if(code)code.textContent=cmd;
      var done=function(){toast.textContent='Команда скопирована — вставьте её в Claude Code: '+cmd};
      if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(cmd).then(done,function(){
        toast.textContent='Скопируйте команду: '+cmd})}else{toast.textContent='Скопируйте команду: '+cmd}
    })
  });
  try{if(sessionStorage.getItem('mros-updated')){sessionStorage.removeItem('mros-updated');flash('Файл обновлён')}}catch(e){}
  window.mrosFlash=flash;
  if(window.MROS_SERVED)document.documentElement.classList.add('served');
  // an evidence link opens the collapsed list it points into
  function reveal(){var el=location.hash&&document.getElementById(location.hash.slice(1)),d=el&&el.closest('details');
    if(d&&!d.open){d.open=true;el.scrollIntoView({block:'center'})}}
  window.addEventListener('hashchange',reveal);reveal();
  var printBtn=document.querySelector('[data-print]'),csvBtn=document.querySelector('[data-csv]');
  if(printBtn)printBtn.addEventListener('click',function(){window.print()});
  if(csvBtn)csvBtn.addEventListener('click',function(){
    var text=document.getElementById('claims-csv').textContent.split('<\\\\/').join('</').trim(),a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob(['\\ufeff'+text],{type:'text/csv;charset=utf-8'}));
    a.download=csvBtn.getAttribute('data-csv');a.click();setTimeout(function(){URL.revokeObjectURL(a.href)},1000)});
  // mark the section being read; keep its link visible without moving the page
  var links={},bar=document.querySelector('.nav ul');
  document.querySelectorAll('.nav a').forEach(function(a){links[a.getAttribute('href').slice(1)]=a});
  if('IntersectionObserver' in window&&bar){var seen=new IntersectionObserver(function(es){es.forEach(function(e){
    if(!e.isIntersecting)return;Object.keys(links).forEach(function(k){links[k].removeAttribute('aria-current')});
    var a=links[e.target.id];if(!a)return;a.setAttribute('aria-current','true');
    bar.scrollLeft=a.offsetLeft-bar.offsetLeft-24})},{rootMargin:'-20% 0px -70% 0px'});
    document.querySelectorAll('section.stage').forEach(function(s){seen.observe(s)})}
  // print the whole research: open every collapsed block, close it again afterwards
  var opened=[];
  window.addEventListener('beforeprint',function(){document.querySelectorAll('details:not([open])').forEach(function(d){
    d.open=true;opened.push(d)});if(window.lieflat&&lieflat.flush)lieflat.flush()});
  window.addEventListener('afterprint',function(){opened.forEach(function(d){d.open=false});opened=[]});
})();
"""


NO_ATTENTION = "ваше участие не нужно"
GEO_RU = {"RU": "Россия", "KZ": "Казахстан", "BY": "Беларусь", "UZ": "Узбекистан", "AM": "Армения", "GE": "Грузия",
          "TR": "Турция", "CY": "Кипр", "RS": "Сербия", "AE": "ОАЭ", "US": "США", "EU": "Европейский союз", "DE": "Германия",
          "GB": "Великобритания", "FR": "Франция", "ES": "Испания", "IT": "Италия", "PL": "Польша", "IN": "Индия"}


def build(ws: Workspace, problems: list[str] | None = None) -> str:
    problems = problems if problems is not None else []
    cfg = ws.config()
    theme = cfg.get("theme") or "mindhalla"
    reg = registry.load()
    st = state_mod.load(ws)
    slug = cfg["slug"]
    attn_text, attn_html = attention(st, ws, reg, slug)
    attn_unit = re.match(r"<!--attn:([^>]+)-->", attn_html).group(1) if attn_html else None
    attn_html = re.sub(r"^<!--attn:[^>]+-->", "", attn_html)
    shown = [(n, u) for n, u in enumerate(st["units"], 1) if u["status"] in SHOWN]
    sections, cited, by_stage = [], [], []
    for n, u in shown:
        html, ids = stage_section(ws, u, n, reg, theme, problems, attn_html if u["id"] == attn_unit else "")
        sections.append(html)
        cited += ids
        path = ws.stage_dir(u["id"]) / "report.md"
        if path.exists():
            s = summary(ws, u["id"], path.read_text(encoding="utf-8"))
            if s["headline_numbers"]:
                by_stage.append(s["headline_numbers"])
    current = next((u for u in st["units"] if u["status"] not in ("DONE", "SKIPPED")), None)
    stopped = (st.get("stopped") or {}).get("unit")
    if stopped:
        status_line = f"Исследование остановлено на этапе «{registry.public_name(stopped, reg)}»"
    elif current:
        idx = st["units"].index(current) + 1
        status_line = f"Этап {idx} из {len(st['units'])}: {registry.public_name(current['id'], reg)} · {attn_text}"
    else:
        status_line = "Исследование завершено"
    waiting = not stopped and attn_text != NO_ATTENTION
    sources, claims = ledger.sources(ws), ledger.claims(ws)
    active = [c for c in claims.values() if c["status"] == "active"]
    quoted = sum(1 for c in active if c["quotes"])
    done = sum(1 for u in st["units"] if u["status"] == "DONE")
    assumed = sum(1 for u in st["units"] if u.get("basis") == "assumptions")
    skipped = sum(1 for u in st["units"] if u["status"] == "SKIPPED")
    tally = [(done, f"из {len(st['units'])} этапов"),
             (len(sources), plural(len(sources), "источник", "источника", "источников")),
             (quoted, plural(quoted, "факт", "факта", "фактов") + " с дословной цитатой"),
             (assumed, plural(assumed, "этап", "этапа", "этапов") + " на допущениях"),
             (skipped, plural(skipped, "этап пропущен", "этапа пропущено", "этапов пропущено"))]
    counters = "".join(f"<span><b>{n}</b> {esc(word)}</span>" for i, (n, word) in enumerate(tally) if n or i < 3)
    nav = "".join(f'<li><a href="#{u["id"].lower()}">{esc(registry.public_name(u["id"], reg))}</a></li>' for _, u in shown)
    synthetic = '<span class="synthetic">Вымышленные данные</span>' if cfg.get("synthetic") else ""
    place = GEO_RU.get(str(cfg.get("geo", "")).upper(), "")
    scope = "".join(f"<span>{esc(x)}</span>" for x in (place, f"Цены {cfg['year']} года, {CURRENCY.get(cfg['currency'], cfg['currency'])}") if x)
    # the three freshest numbers: the latest stage first, topped up from the stages before it
    big = [nums[0] for nums in reversed(by_stage)][:3]
    big += [n for nums in reversed(by_stage) for n in nums[1:]][:3 - len(big)]
    last = next((u for _, u in reversed(shown) if (ws.stage_dir(u["id"]) / "report.md").exists()), None)
    short = ""
    if last:
        final = last["id"] == st["units"][-1]["id"]
        said = summary(ws, last["id"], (ws.stage_dir(last["id"]) / "report.md").read_text(encoding="utf-8"))["verdict_ru"]
        link = f'<a class="more-link" href="#{last["id"].lower()}">{"Как пришли к решению" if final else "Подробнее об этапе"}</a>'
        label = "Решение" if final else f"Что известно сейчас · {registry.public_name(last['id'], reg)}"
        short = lead_block(label, said, link, big)
    if not sections:
        first = registry.public_name(st["units"][0]["id"], reg) if st["units"] else ""
        sections.append(f'<section class="empty"><div class="wrap"><p>Исследование только начинается. Первый этап — '
                        f'«{esc(first)}». Отчёт будет расти здесь после каждого этапа.</p></div></section>')
    ids = list(dict.fromkeys(cited))
    appendix = ""
    if ids:
        appendix = (f'<section class="appendix" id="evidence"><div class="wrap"><details class="more"><summary>'
                    f'<span class="cl">Источники и утверждения ({len(ids)})</span><span class="op">Свернуть</span>'
                    f'<span class="ic">+</span></summary><div class="mb">{legacy.appendix(ws, ids)}</div></details>'
                    f'<div class="export"><button type="button" class="btn" data-print>Сохранить как PDF</button>'
                    f'<button type="button" class="btn" data-csv="{esc(slug)}-claims.csv">Скачать утверждения в CSV</button></div>'
                    f'</div></section>')
    tokens = lieflat.theme(theme)
    var_css = ":root{" + ";".join(f"--{k.lower()}:{v}" for k, v in tokens.items() if k.isupper() and k != "FONT") + "}"
    head = ("<!doctype html>\n<html lang=\"ru\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            f"<title>{esc(cfg['title'])} — исследование рынка</title>\n{brand.meta_html()}\n"
            f'<meta name="mros-slug" content="{esc(slug)}"><meta name="mros-theme" content="{esc(theme)}">\n'
            "<link rel=\"preconnect\" href=\"https://fonts.googleapis.com\">\n"
            "<link href=\"https://fonts.googleapis.com/css2?family=Onest:wght@300..800&display=swap\" rel=\"stylesheet\">\n"
            f"<style>{var_css}{CSS}{lieflat.css()}</style>\n</head>\n")
    table = claims_csv(claims, sources).replace("</", "<\\/")  # data inside a script tag must not close it
    body = (f'<body>\n<nav class="nav" aria-label="Разделы"><div class="wrap"><div class="brand">{esc(cfg["title"])}'
            f'<span>исследование рынка · by {brand.NAME}</span></div><ul>{nav}</ul></div></nav>\n<main>\n'
            f'<header class="hero"><div class="wrap"><div class="meta"><span>Исследование рынка</span>{scope}'
            f'<span>Обновлено {fmt_date(as_of(st))}</span>{synthetic}</div><h1>{esc(typograph(cfg["title"]))}</h1>'
            f'<p class="status{" wait" if waiting else ""}"><span class="dot"></span>{esc(status_line)}</p></div></header>\n'
            f'{short}\n<section class="path"><div class="wrap">{stepper(st, reg)}'
            f'<p class="counters">{counters}</p>'
            f'</div></section>\n{"".join(sections)}\n{appendix}\n</main>\n'
            f'{brand.footer_html()}\n<div class="flash" role="status" aria-live="polite"></div>\n'
            f'<script type="text/csv" id="claims-csv">{table}</script>\n'
            f'{lieflat.script_tag()}\n<script>{PAGE_JS}</script>\n</body>\n</html>\n')
    return head + body


def write(ws: Workspace, problems: list[str] | None = None) -> Path:
    html = build(ws, problems)
    ws.artifact_path.write_text(html, encoding="utf-8")
    return ws.artifact_path
