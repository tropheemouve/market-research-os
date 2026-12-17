"""Build examples/demo-synthetic — a deterministic, clearly SYNTHETIC end-to-end workspace (F0–F8).

Every page and source is labelled SYNTHETIC: the data are invented to exercise the pipeline mechanics
(ledger, calculators, field ingestion, a pivot, gates, audits, rendering), never as evidence about a real market.
Only public library entry points are used (the same functions the `mros` CLI calls).
Run: `uv run python scripts/build_demo.py`
"""

from __future__ import annotations

import csv
import io
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

os.environ["MROS_TODAY"] = "2026-11-01"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins" / "market-research-os" / "src"))
os.environ["MROS_KB_DIR"] = str(Path(tempfile.gettempdir()) / "mros-demo-kb-unused")

import yaml  # noqa: E402

from mros import calc, ingest, ledger, registry, state, workspace  # noqa: E402
from mros.render import html as render_html  # noqa: E402
from mros.render.fmt import fmt_money, fmt_num, fmt_share, fmt_value  # noqa: E402

TARGET = ROOT / "examples" / "demo-synthetic"
TAG = "SYNTHETIC"
BANNER = "> **SYNTHETIC — вымышленные данные для проверки конвейера.** Рынок, компании и цифры придуманы."


class Demo:
    def __init__(self, root: Path):
        if root.exists():
            shutil.rmtree(root)
        self.ws = workspace.create(root.name, "e2e", "Демо: онлайн-запись для частных стоматологий в Нордландии",
                                   geo="NL-FICT", currency="RUB", year=2026, root=root.parent)
        cfg = self.ws.config()
        cfg["synthetic"] = True
        cfg["kill_criteria"] = ["Меньше 60 % интервью сегмента называют проблему в топ-3 — смена сегмента",
                                "LTV/CAC ниже 1 в пессимистичном сценарии — стоп"]
        cfg["gates"]["thresholds"]["G1"].append({"metric": "sam_v1_rub", "op": ">=", "value": 50_000_000,
                                                 "unit": "RUB", "note": "порог SAM v1 из F0: 50 млн ₽"})
        self.ws.config_path.write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")
        self.reg = registry.load()
        self.tmp = Path(tempfile.mkdtemp(prefix="mros-demo-"))

    # ── ledger helpers ──────────────────────────────────────────────
    def src(self, phase, slug, title, publisher, stype, tier, text, domain="example.org"):
        sid, _ = ledger.add_source(self.ws, url=f"https://{slug}.{domain}/synthetic", title=f"{TAG}: {title}",
                                   publisher=f"{publisher} ({TAG})", source_type=stype, tier=tier, snapshot=text,
                                   published="2026", phase=phase, via="synthetic")
        return sid

    def claim(self, phase, stage, statement, kind="fact", level=2, quotes=(), **kw):
        return ledger.add_claim(self.ws, phase=phase, stage=stage, statement=statement, kind=kind, level=level,
                                quotes=[{"source_id": s, "text": t} for s, t in quotes], **kw)

    def calc(self, phase, name, inputs):
        return calc.register_output(str(self.ws.root), phase, calc.run(name, inputs))

    def derived(self, phase, stage, statement, out, value, unit=None, critical=False):
        return self.claim(phase, stage, statement, kind="derived", level=1, derived_from=out["calc_id"],
                          value=value, unit=unit, critical=critical)

    def chart(self, phase, name, spec):
        spec = {"synthetic": True, **spec}
        (self.ws.stage_dir(phase) / "data" / name).write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n",
                                                              encoding="utf-8")
        return f"```chart\ndata: data/{name}\n```"

    # ── phase helpers ───────────────────────────────────────────────
    def coverage(self, phase, refs):
        rows = ["| № | Задание | Статус | Ссылки |", "|---|---|---|---|"]
        for i, task in enumerate(self.reg.phase(phase)["tasks"], 1):
            words = [w for w in task.split() if not any(ch.isdigit() for ch in w)][:9]
            ref = refs.get(i, refs.get(0, ""))
            rows.append(f"| {i} | {' '.join(words).rstrip(':,;')} | answered | {ref} |")
        return "\n".join(rows)

    def gate(self, phase, measured, recommendation, decision="advance", refuted="ничего", outcome_override=None,
             basis=None):
        gid = self.reg.phase(phase)["gate"]["id"]
        thresholds = self.ws.config()["gates"]["thresholds"][gid]
        inputs = {"gate": gid, "thresholds": thresholds, "measured": measured}
        if basis:
            inputs["basis"] = basis
        out = self.calc(phase, "gate_check", inputs)
        outcome = outcome_override or out["result"]["outcome"]
        rows = []
        for r in out["result"]["criteria"]:
            m = measured.get(r["metric"], {"ref": "—"})
            unit = next((t.get("unit") for t in thresholds if t["metric"] == r["metric"]), None)
            shown_thr = fmt_share(r["threshold"]) if unit == "share" else fmt_value(r["threshold"], unit)
            shown_val = "не измерялось" if r["value"] is None else \
                fmt_share(r["value"]) if unit == "share" else fmt_value(r["value"], unit)
            rows.append(f"| {r['metric']} | {r['op']} {shown_thr} | {shown_val} [{m['ref']}] | {r['outcome']} |")
        table = "\n".join(["| Метрика | Порог | Факт | Исход |", "|---|---|---|---|"] + rows) if rows else \
            "Числовых порогов у этих ворот нет; решение по качественному критерию реестра."
        levels = [ledger.claims(self.ws)[m["ref"]]["evidence_level"] for m in measured.values()] or [1 if basis else 2]
        text = (f"# Ревью ворот {gid}\n\n{BANNER}\n\nВорота: {phase} ({gid})\n"
                f"Что проверяли: {self.reg.phase(phase)['gate']['text_ru']}\n\n## Порог из Ф0 → факт\n\n{table}\n\n"
                f"Максимальный уровень доказательств: {max(levels)}\nЧто опровергнуто: {refuted}\n"
                f"Исход: {outcome}\nРекомендация: {recommendation}\n"
                f"Решение: {decision}\nСледующие гипотезы в работу: см. «Пробелы и допущения».\n")
        (self.ws.stage_dir(phase) / "gate.md").write_text(text, encoding="utf-8")
        return out

    def audit(self, phase, extra=()):
        claims = ledger.claims(self.ws)
        critical = [c for c, v in claims.items() if v["phase"] == phase and v["decision_critical"]
                    and v["status"] == "active"]
        audited = critical + [c for c in extra if c not in critical]
        doc = {"phase": phase, "auditor": "synthetic-auditor", "mode": "standard", "audited_at": "2026-11-01T00:00:00",
               "synthetic": True,
               "claims": [{"claim_id": c, "verdict": "supported", "reason": f"{TAG}: цитата на месте в снимке",
                           "checked": "snapshot"} for c in audited],
               "summary": {"audited": len(audited), "critical_total": len(critical),
                           "critical_audited": len(critical), "unsupported_critical": 0, "weak": 0}}
        (self.ws.stage_dir(phase) / "audit.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n",
                                                             encoding="utf-8")

    def report(self, phase, conclusion, numbers, evidence, gaps, gate_line, coverage_refs, extra=None):
        ph = self.reg.phase(phase)
        parts = [f"# {phase}. {ph['title_ru']} — {TAG}", "", BANNER, "", "## Вывод", "", conclusion, "",
                 "## Ответы на вопросы фазы", "", self.coverage(phase, coverage_refs), "", "## Ключевые числа", ""]
        parts += [f"- {n}" for n in numbers if not n.startswith("```")]
        parts += [p for n in numbers if n.startswith("```") for p in ("", n)]
        parts += ["", "## Доказательства", "", evidence, ""]
        for heading, body in (extra or {}).items():
            parts += [f"## {heading}", "", body, ""]
        parts += ["## Пробелы и допущения", ""] + [f"- {g}" for g in gaps] + ["", "## Ворота", "", gate_line, ""]
        (self.ws.stage_dir(phase) / "report.md").write_text("\n".join(parts), encoding="utf-8")

    def advance(self, phase, note="синтетическое решение: дальше"):
        state.set_status(self.ws, phase, "IN_PROGRESS")
        state.set_status(self.ws, phase, "GATE_PENDING", "ворота пройдены, ждёт решения")
        state.set_status(self.ws, phase, "DONE", note)


# ─────────────────────────────── phases ───────────────────────────────

def f0(d: Demo):
    charter = f"""# Research charter — {TAG}: онлайн-запись для частных стоматологий в Нордландии

{BANNER}

Направление: сервис онлайн-записи и напоминаний для частных стоматологий ({TAG})
Решение: запускать ли сервис онлайн-записи для частных стоматологий в вымышленной Нордландии до конца 2027 года
Тип входа (Ансофф): новый рынок для существующего продукта
Бюджет исследования: 12 недель, 2 человека
Ключевые вопросы: 1. Не убит ли рынок структурно. 2. Есть ли острая боль и у кого. 3. Сходится ли экономика.
Пороги ворот: заданы в config.yaml (G0–G8), SAM v1 не ниже 50 млн ₽
Kill-критерии: меньше 60 % интервью с проблемой в топ-3 — смена сегмента; LTV/CAC ниже 1 в пессимистичном сценарии — стоп
Роли: ведёт интервью / фиксирует / адвокат дьявола
Ритм: синтез по пятницам, ревью на каждых воротах

## Определение рынка

Определение рынка: частные стоматологические клиники, которые организуют запись пациентов, с помощью телефона, мессенджеров и онлайн-сервисов в Нордландии ({TAG}).

## Требует подтверждения заказчиком

- Бюджет на привлечение после исследования ({TAG}).
"""
    (d.ws.root / "charter.md").write_text(charter, encoding="utf-8")
    hyps = [("H01", "Клиники теряют пациентов из-за пропущенных звонков", 5, 1),
            ("H02", "Администратор тратит больше часа в день на запись", 4, 2),
            ("H03", "Клиники платят за сервис записи ежемесячно", 5, 1),
            ("H04", "Партнёры-поставщики оборудования приводят клиники", 3, 1),
            ("H05", "CAC окупается за год", 4, 1), ("H06", "Команда может внедрять за неделю", 3, 3),
            ("H07", "Сети клиник уже закрыты конкурентами", 2, 2), ("H08", "Напоминания снижают неявки", 4, 2),
            ("H09", "Регулирование персональных данных не блокирует", 5, 3),
            ("H10", "Клиники с 3–5 креслами страдают сильнее одиночных", 4, 1),
            ("H11", "Цена до 5 тыс. ₽ в месяц приемлема", 4, 1), ("H12", "Есть интерес к интеграции с МИС", 2, 1)]
    groups = ["customer_problem"] * 3 + ["willingness_to_pay", "channel", "economics", "feasibility_team",
                                         "solution_value", "feasibility_team", "customer_problem",
                                         "willingness_to_pay", "solution_value"]
    hy = {g: [] for g in ("customer_problem", "solution_value", "willingness_to_pay", "channel", "economics",
                          "feasibility_team")}
    for (hid, text, imp, ev), g in zip(hyps, groups, strict=True):
        hy[g].append({"id": hid, "statement_ru": text, "importance": imp, "evidence": ev})
    (d.ws.root / "hypotheses.yaml").write_text(yaml.safe_dump(hy, allow_unicode=True, sort_keys=False),
                                               encoding="utf-8")
    amap = d.calc("F0", "assumption_map", {"hypotheses": [{"id": h, "statement_ru": t, "importance": i,
                                                          "evidence": e} for h, t, i, e in hyps]})
    test_first = len(amap["result"]["test_first"])
    d.chart("F0", "assumption-map.json", {
        "type": "perceptual_map", "title": "Первыми проверяем важные гипотезы без доказательств",
        "subtitle": "карта допущений: доказанность × важность, 1–5", "calc_id": amap["calc_id"], "headline": True,
        "data": {"x_axis": {"low": "нет доказательств", "high": "доказано"},
                 "y_axis": {"low": "неважно", "high": "критично"},
                 "points": [{"label": h["id"], "x": h["evidence"], "y": h["importance"],
                             "highlight": h["quadrant"] == "test_first"} for h in amap["result"]["hypotheses"]]}})
    c_map = d.derived("F0", "D1", f"Гипотез для первоочередной проверки: {test_first} из {len(hyps)} ({TAG})",
                      amap, test_first, "hypotheses")
    d.report("F0", f"Вопрос поставлен: {len(hyps)} гипотез в шести группах. Первыми проверяем те, что важны, но пока "
             f"ничем не подтверждены [{c_map}].",
             [f"Гипотез в работе: {len(hyps)}, из них {test_first} — первоочередные [{c_map}]."],
             f"Карта допущений построена расчётом [{amap['calc_id']}]; пороги ворот записаны в config.yaml до "
             f"сбора данных ({TAG}).",
             ["Бюджет на привлечение после исследования требует подтверждения заказчиком."],
             f"Исход G0 по расчёту — pass [{d.gate('F0', {}, 'переходить к F1')['calc_id']}].",
             {0: f"[{c_map}]"})
    d.audit("F0", [c_map])
    d.advance("F0")


def f1(d: Demo):
    stat = d.src("F1", "stat", "Реестр клиник Нордландии, 2025", "Статистическое бюро Нордландии", "official_stat",
                 "primary", "В Нордландии зарегистрировано 4 200 частных стоматологических клиник. "
                 "Средняя клиника принимает 18 пациентов в день.")
    assoc = d.src("F1", "dental", "Обзор отрасли стоматологии", "Ассоциация стоматологов", "industry_report",
                  "secondary", "По данным ассоциации, в стране работает около 4 300 частных клиник. Рынок "
                  "программ для клиник оценивается в 2,4 млрд рублей в год.", domain="example.net")
    vendor = d.src("F1", "vendor", "Прайс конкурента", "Конкурент А", "company_data", "primary",
                   "Тариф «Клиника»: 4 900 ₽ в месяц за кресло-место, онлайн-запись и напоминания.",
                   domain="example.com")
    law = d.src("F1", "law", "Закон о данных пациентов", "Минздрав Нордландии", "regulation", "primary",
                "Обработка данных пациентов допускается с согласия пациента и хранением на территории страны.",
                domain="example.gov")
    forum = d.src("F1", "forum", "Ветка про пропущенные звонки", "Форум врачей", "voice_of_customer", "secondary",
                  "Администратор не успевает брать трубку, пациенты уходят к соседям — теряем 3–4 записи в день.",
                  domain="example.info")
    c_n = d.claim("F1", "M-B5", f"В Нордландии 4 200 частных стоматологических клиник ({TAG})",
                  quotes=[(stat, "зарегистрировано 4 200 частных стоматологических клиник"),
                          (assoc, "работает около 4 300 частных клиник")], value=4200, unit="клиник",
                  year=2025, critical=True, confidence="high")
    c_mkt = d.claim("F1", "M-B5", f"Рынок программ для клиник — 2,4 млрд ₽ в год ({TAG})", kind="estimate",
                    quotes=[(assoc, "оценивается в 2,4 млрд рублей в год")], value=2.4e9, unit="RUB",
                    currency="RUB", critical=True, confidence="low", note="single-source: оценка ассоциации")
    c_price = d.claim("F1", "M-B6", f"Конкурент А берёт 4 900 ₽ в месяц за кресло ({TAG})",
                      quotes=[(vendor, "4 900 ₽ в месяц за кресло-место")], value=4900, unit="RUB", currency="RUB")
    c_law = d.claim("F1", "M-B3", f"Данные пациентов можно обрабатывать с согласия и при хранении в стране ({TAG})",
                    quotes=[(law, "допускается с согласия пациента")], value=0, unit="blocking")
    c_voc = d.claim("F1", "M-B6", f"«Теряем 3–4 записи в день» — прокси ({TAG})",
                    quotes=[(forum, "теряем 3–4 записи в день")], note="прокси")
    a_share = d.claim("F1", "M-B5", f"Доля клиник, готовых к онлайн-записи, — 30 % ({TAG})", kind="assumption",
                      level=1, value=0.3, unit="share", confidence="low", note="допущение, проверяется в F3")
    a_price = d.claim("F1", "M-B5", f"Средний чек — 48 000 ₽ в год на клинику ({TAG})", kind="assumption", level=1,
                      value=48000, unit="RUB", currency="RUB", confidence="low", note="допущение")
    a_seg = d.claim("F1", "M-B6", f"Сегментов-кандидатов с доступом к людям — 3 ({TAG})", kind="assumption",
                    level=1, value=3, unit="segments")
    a_sw = d.claim("F1", "M-B5", f"Доля софта для записи в рынке программ — 3 % ({TAG})", kind="assumption",
                   level=1, value=0.03, unit="share", confidence="low")
    td = d.calc("F1", "top_down", {"base": {"value": 2.4e9, "claim": c_mkt},
                                   "filters": [{"name": "запись", "share": {"value": 0.03, "claim": a_sw}}]})
    bu = d.calc("F1", "bottom_up", {"N": {"value": 4200, "claim": c_n}, "p": {"value": 0.3, "claim": a_share},
                                    "f": 1, "price": {"value": 48000, "claim": a_price}})
    tri = d.calc("F1", "triangulate", {"values": [{"name": "top_down", "value": td["result"]["value"]},
                                                  {"name": "bottom_up", "value": bu["result"]["value"]}]})
    sens = d.calc("F1", "sensitivity", {"target": "bottom_up", "base": {"N": 4200, "p": 0.3, "f": 1, "price": 48000},
                                        "vary": {"p": [0.2, 0.4], "price": [36000, 60000], "N": [4000, 4400]}})
    c_td = d.derived("F1", "M-B5", f"SAM v1 сверху вниз — {fmt_money(td['result']['value'])} ({TAG})", td,
                     td["result"]["value"], "RUB", critical=True)
    c_bu = d.derived("F1", "M-B5", f"SAM v1 снизу вверх — {fmt_money(bu['result']['value'])} ({TAG})", bu,
                     bu["result"]["value"], "RUB", critical=True)
    c_tri = d.derived("F1", "M-B5", f"Две оценки SAM расходятся в {fmt_num(tri['result']['ratio'])} раза ({TAG})",
                      tri, tri["result"]["ratio"], "ratio")
    ch_tam = d.chart("F1", "tam.json", {"type": "tam", "title": "Софт для записи — малая доля рынка программ",
                                        "subtitle": "₽ в год", "currency": "RUB",
                                        "source_ids": [c_mkt, c_td], "calc_id": td["calc_id"],
                                        "data": {"levels": [{"label": "TAM", "value": 2.4e9},
                                                            {"label": "SAM", "value": td["result"]["value"]}]}})
    ch_t = d.chart("F1", "tornado.json", {"type": "tornado", "title": "SAM сильнее всего зависит от доли клиник",
                                          "subtitle": "₽ в год · низкое и высокое значение допущений",
                                          "currency": "RUB", "calc_id": sens["calc_id"],
                                          "data": {"base_value": sens["result"]["base_output"],
                                                   "rows": [{"label": r["input"], "low": r["low"], "high": r["high"],
                                                             "out_low": r["out_low"], "out_high": r["out_high"]}
                                                            for r in sens["result"]["rows"]]}})
    ch_ff = d.chart("F1", "forces.json", {"type": "five_forces", "title": "Сильнее всего давят субституты",
                                          "subtitle": "оценка силы", "source_ids": [c_price, c_voc],
                                          "data": {"forces": [{"name": "Соперничество", "level": "medium", "facts": 1},
                                                              {"name": "Новые игроки", "level": "low", "facts": 0},
                                                              {"name": "Покупатели", "level": "medium", "facts": 1},
                                                              {"name": "Поставщики", "level": "low", "facts": 0},
                                                              {"name": "Субституты (телефон, мессенджеры)",
                                                               "level": "high", "facts": 1}]}})
    gate = d.gate("F1", {"blocking_factors": {"value": 0, "ref": c_law},
                         "candidate_segments_with_access": {"value": 3, "ref": a_seg},
                         "sam_v1_rub": {"value": bu["result"]["value"], "ref": c_bu}},
                  "переходить к F2 после решения человека: следующая фаза полевая")
    d.report("F1", f"Рынок открыт: законы не мешают [{c_law}]. Доступный рынок по двум независимым расчётам — "
             f"{fmt_money(bu['result']['value'])} и {fmt_money(td['result']['value'])} в год [{c_bu}, {c_td}].",
             [f"Частных клиник — {fmt_num(4200)} [{c_n}].",
              f"Рынок программ для клиник — {fmt_money(2.4e9)}, одна оценка [{c_mkt}].",
              f"Доступный рынок (SAM) сверху вниз — {fmt_money(td['result']['value'])} [{c_td}]; снизу вверх — "
              f"{fmt_money(bu['result']['value'])} [{c_bu}]; расхождение ×{fmt_num(tri['result']['ratio'])} [{c_tri}].",
              ch_tam, ch_t],
             f"Конкурент берёт {fmt_money(4900)} в месяц за кресло [{c_price}]. На форуме врачи пишут, что теряют "
             f"записи из-за пропущенных звонков [{c_voc}] — это прокси, уровень 2.\n\n{ch_ff}",
             [f"Доля клиник, готовых к онлайн-записи, {fmt_share(0.3)} — допущение [{a_share}].",
              f"Средний чек {fmt_money(48000)} в год — допущение [{a_price}]."],
             f"Исход G1 по расчёту — {gate['result']['outcome']} [{gate['calc_id']}].",
             {1: f"[{c_n}]", 2: f"[{c_law}]", 3: f"[{c_price}]", 4: f"[{c_bu}, {c_td}]", 5: f"[{c_voc}]",
              6: f"[{a_seg}]", 7: f"[{a_seg}]"},
             {"Сегменты-кандидаты": f"Три сегмента с доступом к людям [{a_seg}]: клиники с одним врачом, клиники с "
                                    f"3–5 креслами, небольшие сети ({TAG})."})
    d.audit("F1", [c_voc, c_price])
    d.advance("F1")
    return {"n": c_n, "price": c_price, "td": c_td, "bu": c_bu}


INTERVIEW = ("{tag}. Интервьюер: Когда в последний раз у вас срывалась запись пациента?\n"
             "Респондент {rid} ({seg}): {story} Пробовали {workaround}. {top3}\n"
             "Интервьюер: Сколько это стоит? Респондент: {cost}\n")


def f2(d: Demo):
    def transcripts(seg, n, yes_count, workaround_count):
        out = []
        for i in range(n):
            rid = f"{seg[:2].upper()}{i + 1:02d}"
            top = i < yes_count
            wa = i < workaround_count
            text = INTERVIEW.format(
                tag=TAG, rid=rid, seg=seg,
                story="На прошлой неделе пациент не дозвонился и ушёл к соседней клинике." if top else
                "Срывов почти не было, пациенты пишут в мессенджер.",
                workaround="таблицу и второй телефон у администратора" if wa else "ничего специально не делали",
                top3="Проблема записи — в тройке главных для клиники." if top else
                "Это не главная проблема, важнее найм врачей.",
                cost="примерно 3 потерянных пациента в неделю." if top else "почти ничего.") * 2
            out.append((rid, text, top, wa))
        return out

    rows_a, rows_b, claims_a, claims_b = [], [], [], []
    for seg, data, rows, claims in (("одиночные клиники", transcripts("одиночные клиники", 12, 5, 6), rows_a, claims_a),
                                    ("клиники 3–5 кресел", transcripts("клиники 3–5 кресел", 14, 11, 12), rows_b,
                                     claims_b)):
        for rid, text, top, wa in data:
            f = d.tmp / f"{rid}.md"
            f.write_text(text, encoding="utf-8")
            _, sid = ingest.ingest_interview(d.ws, f, seg, "2026-11-01", rid, "A, B", "F2", synthetic=True)
            quote = "в тройке главных для клиники" if top else "Это не главная проблема"
            cid = d.claim("F2", "D3", f"{rid}: проблема записи {'в топ-3' if top else 'не в топ-3'} ({TAG})",
                          quotes=[(sid, quote)], value=1 if top else 0, unit="flag")
            claims.append(cid)
            rows.append({"segment": seg, "top3": {"value": "yes" if top else "no", "claim": cid},
                         "workaround": "yes" if wa else "no"})

    def measure(rows, seg):
        ct = d.calc("F2", "crosstab", {"rows": rows, "row": "top3", "col": "segment"})
        cw = d.calc("F2", "crosstab", {"rows": rows, "row": "workaround", "col": "segment"})
        share = next(r for r in ct["result"]["table"] if r["row"] == "yes")["cells"][seg]["share"]
        wshare = next(r for r in cw["result"]["table"] if r["row"] == "yes")["cells"][seg]["share"]
        n = ct["result"]["columns"][seg]
        c1 = d.derived("F2", "D3", f"Сегмент «{seg}»: проблема в топ-3 у {fmt_share(share)} интервью ({TAG})", ct,
                       share, "share", critical=True)
        c2 = d.derived("F2", "D3", f"Сегмент «{seg}»: костыль или траты у {fmt_share(wshare)} ({TAG})", cw, wshare,
                       "share")
        c3 = d.derived("F2", "D3", f"Сегмент «{seg}»: интервью — {n} ({TAG})", ct, n, "interviews")
        return {"share_interviews_problem_top3": {"value": share, "ref": c1, "evidence_level": 2},
                "share_with_workaround_or_spend": {"value": wshare, "ref": c2},
                "interviews_per_segment": {"value": n, "ref": c3}}, (c1, share)

    state.set_status(d.ws, "F2", "IN_PROGRESS", "сегмент 1: одиночные клиники")
    m1, (c1a, s1) = measure(rows_a, "одиночные клиники")
    g1 = d.gate("F2", m1, "pivot сегмента: проблема не острая", decision="pivot")
    state.set_status(d.ws, "F2", "GATE_PENDING", f"сегмент 1: {g1['result']['outcome']}")
    state.event(d.ws, "F2 gate G2: сегмент «одиночные клиники» — fail (5 из 12), решение человека: pivot сегмента")
    state.set_status(d.ws, "F2", "IN_PROGRESS", "pivot: сегмент 2 — клиники 3–5 кресел")
    m2, (c1b, s2) = measure(rows_b, "клиники 3–5 кресел")
    g2 = d.gate("F2", m2, "переходить к F3 (полевая фаза — решение человека)",
                refuted=f"острая боль у одиночных клиник: {fmt_share(s1)} < порога [{c1a}]")
    chart = d.chart("F2", "segments.json", {"type": "bar", "title": "Боль острее у клиник с 3–5 креслами",
                                           "subtitle": "доля интервью с проблемой в топ-3", "unit": "share",
                                           "source_ids": [c1a, c1b],
                                           "data": {"items": [{"label": "Клиники 3–5 кресел", "value": s2},
                                                              {"label": "Одиночные клиники", "value": s1}],
                                                    "highlight": "Клиники 3–5 кресел"}})
    d.report("F2", f"Острая проблема есть у клиник на 3–5 кресел: о ней говорят в {fmt_share(s2)} интервью [{c1b}]. "
             f"У одиночных клиник — только в {fmt_share(s1)} [{c1a}], поэтому сегмент сменили.",
             [f"Клиники 3–5 кресел: проблема в топ-3 — {fmt_share(s2)} [{c1b}].",
              f"Одиночные клиники: {fmt_share(s1)} [{c1a}].", chart],
             f"Двадцать шесть синтетических транскриптов загружены через ingest; каждое кодирование — отдельное "
             f"утверждение со ссылкой на транскрипт, например [{claims_b[0]}] и [{claims_a[-1]}].",
             ["Частота проблемы измерена только в интервью; доля по рынку — задача F3."],
             f"Исход G2 по расчёту — {g2['result']['outcome']} [{g2['calc_id']}].",
             {0: f"[{c1b}]"},
             {"Pivot сегмента": f"Первый прогон ворот G2 провалился [{g1['calc_id']}]: у одиночных клиник проблема "
                                f"не острая. Решение человека — pivot сегмента, возврат к кандидатам из F1."})
    d.audit("F2", [claims_b[0], claims_a[0]])
    state.set_status(d.ws, "F2", "GATE_PENDING", "сегмент 2 прошёл")
    state.set_status(d.ws, "F2", "DONE", "синтетическое решение: дальше")
    return {"share": c1b}


def f3(d: Demo, f1c, f2c):
    """F3 modelled on assumptions (PROTOCOL 9a): the survey was not run, the numbers are labelled ranges."""
    state.set_status(d.ws, "F3", "AWAITING_FIELD_DATA", "кит опроса готов")
    state.decide(d.ws, "F3", "assume", "демо: опрос не проводили", via="auto")
    lo, base, hi = 0.55, 0.62, 0.70
    c_share = d.claim("F3", "M-C8", f"Доля клиник 3–5 кресел с проблемой — {fmt_num(lo * 100)}–{fmt_share(hi)}, базово "
                      f"{fmt_share(base)}: интервью F2 дали больше, но они смещены к активным клиникам ({TAG})",
                      kind="assumption", level=1, value=base, unit="share", confidence="low", critical=True)
    a_clin = d.claim("F3", "M-B5", f"Клиник с 3–5 креслами — 40 % всех частных клиник ({TAG})", kind="assumption",
                     level=1, value=0.4, unit="share", confidence="low")
    runs = {}
    for name, val in (("низкий", lo), ("базовый", base), ("высокий", hi)):
        runs[name] = d.calc("F3", "bottom_up", {"N": {"value": 4200, "claim": f1c["n"]},
                                                "p": {"value": 0.4, "claim": a_clin},
                                                "f": {"value": val, "claim": c_share}, "price": 48000})
    c_bu2 = d.derived("F3", "M-B5", f"SAM v2 сегмента на допущениях — {fmt_money(runs['низкий']['result']['value'])}–"
                      f"{fmt_money(runs['высокий']['result']['value'])} ({TAG})", runs["базовый"],
                      runs["базовый"]["result"]["value"], "RUB", critical=True)
    seg_score = d.calc("F3", "weighted_score", {"criteria": [{"name": "размер", "weight": 3},
                                                             {"name": "острота", "weight": 3},
                                                             {"name": "доступ", "weight": 2}],
                                                "options": [{"name": "клиники 3–5 кресел", "scores": {"размер": 3,
                                                             "острота": 5, "доступ": 4}},
                                                            {"name": "сети", "scores": {"размер": 4, "острота": 3,
                                                                                       "доступ": 2}}]})
    c_seg = d.derived("F3", "M-C9", f"Плацдарм — клиники 3–5 кресел ({TAG})", seg_score,
                      seg_score["result"]["options"][0]["score"], "score")
    g = d.gate("F3", {}, "переходить к F4; долю подтвердить опросом до запуска рекламы", basis="assumptions")
    chart = d.chart("F3", "sam-range.json", {
        "type": "bar", "title": "Сегмент стоит десятки миллионов при любом допущении",
        "subtitle": "SAM v2 при доле клиник с проблемой 55, 62 и 70 % · на допущениях", "unit": "RUB",
        "calc_id": runs["базовый"]["calc_id"], "headline": True,
        "data": {"items": [{"label": f"{k} ({fmt_share(v)})", "value": runs[k]["result"]["value"]}
                           for k, v in (("низкий", lo), ("базовый", base), ("высокий", hi))],
                 "highlight": f"базовый ({fmt_share(base)})"}})
    d.report("F3", f"На допущениях: проблема есть у {fmt_num(lo * 100)}–{fmt_share(hi)} клиник сегмента [{c_share}]. "
             f"Это оценка по интервью [{f2c['share']}], опрос не проводили. Даже в низком варианте сегмент стоит "
             f"{fmt_money(runs['низкий']['result']['value'])} в год [{c_bu2}]. Начинать стоит с клиник на 3–5 кресел "
             f"[{c_seg}].",
             [f"Доля с проблемой — {fmt_share(base)} [{c_share}].",
              f"Размер сегмента (SAM) — {fmt_money(runs['базовый']['result']['value'])} [{c_bu2}].", chart],
             f"Опрос не проводили: этап смоделирован на допущениях [{c_share}], [{a_clin}]; три расчёта размера "
             f"сегмента [{runs['низкий']['calc_id']}], [{runs['базовый']['calc_id']}], [{runs['высокий']['calc_id']}].",
             [f"Доля клиник с проблемой — допущение [{c_share}].",
              f"Доля клиник 3–5 кресел {fmt_share(0.4)} — допущение [{a_clin}]."],
             f"Исход G3 по расчёту — {g['result']['outcome']} [{g['calc_id']}]: объём опроса не измерялся.",
             {0: f"[{c_share}]"})
    d.audit("F3", [c_share])
    state.set_status(d.ws, "F3", "GATE_PENDING", "на допущениях, ждёт решения")
    state.set_status(d.ws, "F3", "DONE", "синтетическое решение: дальше, долю проверить опросом")


def f4(d: Demo):
    kano_src = d.src("F4", "kano", "Короткий Kano-опрос", "Полевой опрос", "field_survey", "primary",
                     "Kano-опрос: 40 ответов клиник 3–5 кресел.", domain="example.edu")
    c_k = d.claim("F4", "M-C11", f"Kano-опрос: 40 ответов ({TAG})", quotes=[(kano_src, "Kano-опрос: 40 ответов")],
                  value=40, unit="responses")
    rows = [{"feature": "напоминания", "functional": "like", "dysfunctional": "dislike"}] * 30 + \
           [{"feature": "интеграция с МИС", "functional": "neutral", "dysfunctional": "neutral"}] * 10
    kano = d.calc("F4", "kano", {"rows": rows, "source": {"value": "kano", "claim": c_k}})
    c_kr = d.derived("F4", "M-C11", f"Напоминания — одномерная функция по Кано ({TAG})", kano, 30, "responses")
    d.chart("F4", "kano.json", {
        "type": "bar", "title": "Напоминания клиники ждут как прямую ценность",
        "subtitle": "ответы Kano-опроса по функциям", "unit": "ответов", "calc_id": kano["calc_id"], "headline": True,
        "data": {"items": [{"label": f["feature"], "value": f["n"]} for f in kano["result"]["features"]],
                 "highlight": "напоминания", "sort": True}})
    concepts = [d.claim("F4", "D6", f"Концепция {i}: {t} ({TAG})", kind="assumption", level=1)
                for i, t in ((1, "запись + напоминания"), (2, "запись через мессенджер"), (3, "сервис с оператором"))]
    g = d.gate("F4", {}, "переходить к F5")
    d.report("F4", f"Выбрали запись с напоминаниями [{concepts[0]}]. Напоминания клиники считают обязательными: без них "
             f"сервис не нужен [{c_kr}].", [f"Ответов в опросе Кано: {fmt_num(40)} [{c_k}]."],
             f"Три принципиально разные концепции [{', '.join(concepts)}], включая сервисную; расчёт Кано "
             f"[{kano['calc_id']}].", ["Реализуемость оценена командой без замеров."],
             f"Исход G4 — {g['result']['outcome']} [{g['calc_id']}].", {0: f"[{concepts[0]}]"})
    d.audit("F4", [c_k])
    d.advance("F4")


def f5(d: Demo):
    def card(cid, believed, observed, metrics, level, units=None, critical=False):
        p = d.tmp / f"{cid}.json"
        p.write_text(json.dumps({"hypothesis_id": cid, "stage": "D7", "method": "synthetic experiment", "date": "2026-11-01",
                                 "believed": believed, "observed": f"{observed} ({TAG})", "metrics": metrics,
                                 "units": units or {}, "evidence_level": level, "what_we_learned_ru": "гипотеза подтверждена",
                                 "decision_ru": "продолжаем: порог выполнен",
                                 "next_action_ru": "переходим к следующей рискованной гипотезе", "critical": critical, "synthetic": True},
                                ensure_ascii=False), encoding="utf-8")
        return ingest.ingest_experiment(d.ws, p, "F5", synthetic=True)[1]

    e1 = card("H03-smoke", "клиники оставят заявку на тариф", "лендинг с ценой, 2 канала",
              {"Посетители": 2000, "Заявки": 64, "CPL": 1500}, 3, {"CPL": "RUB"})
    e2 = card("H03-preorder", "клиники внесут предоплату", "предоплата за первый месяц",
              {"Предоплаты": 6, "Уровень": 5}, 5, critical=True)
    lvl_src = ledger.claims(d.ws)[e2[1]]["source_ids"][0]
    c_lvl = d.claim("F5", "D7", f"Высший уровень доказательств — 5 (деньги) ({TAG})",
                    quotes=[(lvl_src, "Уровень доказательства: 5")], level=5, value=5, unit="level")
    g = d.gate("F5", {"max_evidence_level": {"value": 5, "ref": c_lvl, "evidence_level": 5},
                      "customers_with_commitment_or_money": {"value": 6, "ref": e2[0], "evidence_level": 5}},
               "переходить к F6")
    chart = d.chart("F5", "funnel.json", {"type": "funnel", "title": "До предоплаты доходит каждая десятая заявка",
                                         "subtitle": "smoke test и предоплаты", "source_ids": [e1[0], e2[0]],
                                         "data": {"steps": [{"label": "Посетители", "value": 2000},
                                                            {"label": "Заявки", "value": 64},
                                                            {"label": "Предоплаты", "value": 6}]}})
    d.report("F5", f"Спрос подтверждён деньгами: {fmt_num(6)} клиник внесли предоплату [{e2[0]}]. Это самый сильный "
             f"уровень доказательств [{c_lvl}].", [f"Заявки: {fmt_num(64)} из {fmt_num(2000)} посетителей [{e1[0]}, {e1[1]}].",
                                    f"Цена заявки — {fmt_money(1500)} [{e1[2]}].", chart],
             f"Карточки выводов загружены через ingest; пороги XYZ записаны до запуска [{e1[1]}].",
             ["Удержание после первого месяца ещё не измерено."],
             f"Исход G5 по расчёту — {g['result']['outcome']} [{g['calc_id']}].", {0: f"[{e2[0]}]"})
    d.audit("F5", [e1[0]])
    d.advance("F5")
    return {"cpl": e1[2], "leads": e1[1], "pre": e2[0]}


def f6(d: Demo, f5c):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["too_cheap", "cheap", "expensive", "too_expensive"])
    for i in range(150):
        w.writerow([1000 + 20 * i, 2000 + 20 * i, 3000 + 20 * i, 4000 + 20 * i])
    vw_src = d.src("F6", "vw", "Ценовой опрос Van Westendorp", "Полевой опрос", "field_survey", "primary",
                   "Ценовой опрос: 150 ответов клиник 3–5 кресел.\n" + buf.getvalue(), domain="example.edu")
    c_vw = d.claim("F6", "M-C10", f"Ценовой опрос: 150 ответов ({TAG})",
                   quotes=[(vw_src, "Ценовой опрос: 150 ответов")], value=150, unit="responses")
    vw = d.calc("F6", "van_westendorp", {"rows": list(csv.DictReader(io.StringIO(buf.getvalue()))),
                                         "source": {"value": "vw", "claim": c_vw}})
    opp = vw["result"]["OPP"]
    c_opp = d.derived("F6", "M-C10", f"Оптимальная цена — {fmt_money(opp)} в месяц ({TAG})", vw, opp, "RUB",
                      critical=True)
    ue_ads = d.calc("F6", "unit_economics", {"marketing_spend": 96000, "new_customers": 6, "arpu": 4000,
                                             "gross_margin": 0.8, "monthly_churn": 0.03,
                                             "cpl": {"value": 1500, "claim": f5c["cpl"]}})
    c_cac = d.derived("F6", "M-C12", f"CAC в рекламном канале — {fmt_money(ue_ads['result']['cac'])} ({TAG})",
                      ue_ads, ue_ads["result"]["cac"], "RUB", critical=True)
    sc = d.calc("F6", "weighted_score", {"criteria": [{"name": "охват", "weight": 2}, {"name": "стоимость", "weight": 3}],
                                         "options": [{"name": "реклама", "scores": {"охват": 4, "стоимость": 3}},
                                                     {"name": "партнёры", "scores": {"охват": 3, "стоимость": 4}}]})
    c_ch = d.derived("F6", "M-C12", f"Каналов с известным CAC — 2 ({TAG})", sc, 2, "channels")
    g = d.gate("F6", {"channels_with_known_cac": {"value": 2, "ref": c_ch}}, "переходить к F7")
    chart = d.chart("F6", "vw.json", {"type": "van_westendorp", "title": f"Приемлемая цена — от {fmt_money(vw['result']['PMC'])} до {fmt_money(vw['result']['PME'])}",
                                      "subtitle": "доля ответивших", "currency": "RUB",
                                      "calc_id": vw["calc_id"],
                                      "data": {"curves": vw["result"]["curves"],
                                               "points": {k: vw["result"][k] for k in ("PMC", "OPP", "IPP", "PME")}}})
    d.report("F6", f"Цена около {fmt_money(opp)} в месяц попадает в приемлемый диапазон [{c_opp}]. Стоимость "
             f"привлечения известна для двух каналов [{c_ch}].", [f"Стоимость клиента из рекламы — {fmt_money(ue_ads['result']['cac'])} [{c_cac}].", chart],
             f"Van Westendorp на 150 синтетических ответах [{c_vw}]; scorecard каналов [{sc['calc_id']}].",
             ["Позиционирование проверено только на лендинге."],
             f"Исход G6 по расчёту — {g['result']['outcome']} [{g['calc_id']}].", {0: f"[{c_opp}]"},
             {"Позиционирование": f"Для клиник с 3–5 креслами, которые теряют пациентов на телефоне, сервис — онлайн-"
                                  f"запись с напоминаниями; в отличие от второго телефона администратора он работает "
                                  f"круглосуточно [{c_opp}]."})
    d.audit("F6", [c_vw])
    d.advance("F6")
    return {"cac": c_cac, "opp": c_opp}


def f7(d: Demo, f6c):
    a_gm = d.claim("F7", "M-D13", f"Валовая маржа — 80 % ({TAG})", kind="assumption", level=1, value=0.8,
                   unit="share", confidence="low")
    a_churn = d.claim("F7", "M-D13", f"Отток — 3 % в месяц, удержание не измерено ({TAG})", kind="assumption",
                      level=1, value=0.03, unit="share", confidence="low")
    ue = d.calc("F7", "unit_economics", {"cac": {"value": 16000, "claim": f6c["cac"]}, "arpu": 4000,
                                         "gross_margin": {"value": 0.8, "claim": a_gm},
                                         "monthly_churn": {"value": 0.03, "claim": a_churn}})
    r = ue["result"]
    c_ltv = d.derived("F7", "M-D13", f"LTV/CAC — {fmt_num(r['ltv_to_cac'])} ({TAG})", ue, r["ltv_to_cac"], "ratio",
                      critical=True)
    c_pb = d.derived("F7", "M-D13", f"Окупаемость CAC — {fmt_num(r['cac_payback_months'])} мес. ({TAG})", ue,
                     r["cac_payback_months"], "months", critical=True)
    sc = d.calc("F7", "scenarios", {"target": "bottom_up", "base": {"N": 1680, "p": 0.1, "f": 12, "price": 4000},
                                    "scenarios": {"pessimistic": {"N": 1500, "p": 0.05, "price": 3500},
                                                  "base": {},
                                                  "optimistic": {"N": 1800, "p": 0.15, "price": 4500}}})
    vals = {k: v["result"]["value"] for k, v in sc["result"]["scenarios"].items()}
    c_base = d.derived("F7", "M-D13", f"Выручка в базовом сценарии — {fmt_money(vals['base'])} в год ({TAG})", sc,
                       vals["base"], "RUB")
    g = d.gate("F7", {"ltv_to_cac": {"value": r["ltv_to_cac"], "ref": c_ltv},
                      "cac_payback_months": {"value": r["cac_payback_months"], "ref": c_pb}}, "переходить к F8")
    chart = d.chart("F7", "scenarios.json", {"type": "scenarios", "title": "Выручка растёт во всех трёх сценариях",
                                            "subtitle": "₽ в год", "currency": "RUB",
                                            "calc_id": sc["calc_id"],
                                            "data": {"x_labels": ["Год 1", "Год 2"],
                                                     "scenarios": {k: [v * 0.5, v] for k, v in vals.items()}}})
    d.report("F7", f"Экономика сходится: клиент приносит в {fmt_num(r['ltv_to_cac'])} раза больше, чем стоит его "
             f"привлечь (LTV/CAC) [{c_ltv}]. Привлечение окупается за {fmt_num(r['cac_payback_months'])} мес. [{c_pb}].",
             [f"Выручка в базовом сценарии — {fmt_money(vals['base'])} в год [{c_base}].", chart],
             f"Юнит-экономика [{ue['calc_id']}] и сценарии [{sc['calc_id']}] посчитаны калькуляторами.",
             [f"Отток {fmt_share(0.03)} в месяц — допущение до измерения удержания [{a_churn}]."],
             f"Исход G7 по расчёту — {g['result']['outcome']} [{g['calc_id']}].", {0: f"[{c_ltv}]"})
    d.audit("F7")
    d.advance("F7")
    return {"ltv": c_ltv}


def f8(d: Demo, f5c, f7c):
    crit = ["demand_evidence", "problem_acuity", "beachhead_size", "competitive_intensity", "channel_cac",
            "unit_economics", "team_fit", "problem_frequency", "market_growth", "regulatory_risk"]
    scores = dict(zip(crit, [5, 4, 3, 3, 4, 4, 3, 5, 3, 4], strict=True))
    out = d.calc("F8", "scorecard", {"scores": {k: {"score": v, "evidence": [f5c["pre"]]} for k, v in scores.items()},
                                     "phases_completed": ["F0", "F1", "F2", "F3", "F4", "F5", "F6", "F7"]})
    total, verdict = out["result"]["total"], out["result"]["verdict"]
    c_tot = d.derived("F8", "M-D15", f"Итог scorecard — {fmt_num(total)} из 100, вердикт {verdict} ({TAG})", out,
                      total, "points", critical=True)
    names = {c["id"]: c["name_ru"] for c in d.reg.scorecard["criteria"]}
    weights = {c["id"]: c["weight"] for c in d.reg.scorecard["criteria"]}
    sc_chart = {"type": "scorecard", "title": f"Направление набирает {fmt_num(total)} баллов из 100: запускать",
                "subtitle": "вес × балл / 5", "calc_id": out["calc_id"],
                "data": {"criteria": [{"name": names[k], "weight": weights[k], "score": v} for k, v in scores.items()],
                         "total": total, "verdict": verdict, "thresholds": {"go": 70, "pivot": 50}}}
    chart = d.chart("F8", "scorecard.json", sc_chart)
    g = d.gate("F8", {}, "go с метриками первых трёх месяцев", decision="advance")
    d.report("F8", f"Заходить на рынок: {fmt_num(total)} баллов из 100 [{c_tot}], ни одно стоп-правило не сработало. "
             f"Условие: до масштабной рекламы подтвердить опросом долю клиник с проблемой, потому что этап «Считаем, "
             f"сколько таких» сделан на допущениях.",
             [f"Итоговая оценка по 10 критериям — {fmt_num(total)} баллов [{c_tot}].", chart],
             f"Спрос подтверждён предоплатами [{f5c['pre']}], экономика — [{f7c['ltv']}].",
             ["Удержание измеряется в первые 90 дней после запуска."],
             f"Исход G8 — {g['result']['outcome']} [{g['calc_id']}].", {0: f"[{c_tot}]"},
             {"Решение": f"Запускать с условием: через 90 дней удержание не ниже допущения F7 [{f7c['ltv']}]; иначе — "
                         "возврат к F7. Pre-mortem: главный риск — отток после первого месяца.\n\n<!-- mros:allow-number 90 -->"})
    d.audit("F8")
    (d.ws.stage_dir("F8") / "data").mkdir(parents=True, exist_ok=True)
    final = d.ws.root / "final"
    final.mkdir(exist_ok=True)
    (final / "data").mkdir(exist_ok=True)
    (final / "data" / "scorecard.json").write_text(json.dumps({"synthetic": True, **sc_chart}, ensure_ascii=False,
                                                              indent=2) + "\n", encoding="utf-8")
    (final / "executive-summary.md").write_text(
        f"# Итог: {TAG} — онлайн-запись для стоматологий Нордландии\n\n{BANNER}\n\n## Решение\n\n"
        f"Заходить на рынок: {fmt_num(total)} баллов из 100 [{c_tot}]. Спрос подтверждён деньгами [{f5c['pre']}], "
        f"экономика сходится [{f7c['ltv']}].\n\n```chart\ndata: data/scorecard.json\n```\n\n## Что проверить за первые три месяца\n\n"
        f"- Удержание клиник после первого месяца (сейчас допущение) [{f7c['ltv']}].\n", encoding="utf-8")
    state.set_status(d.ws, "F8", "IN_PROGRESS")
    state.set_status(d.ws, "F8", "GATE_PENDING", "решение человека")
    state.set_status(d.ws, "F8", "DONE", "синтетическое решение: go")
    return total


def write_summaries(d: Demo) -> None:
    """summary.json for every stage, taken from the stage's own report (same values, same refs)."""
    from mros import schemas
    from mros.render import artifact

    units = list(d.ws.units())
    for i, uid in enumerate(units):
        text = (d.ws.stage_dir(uid) / "report.md").read_text(encoding="utf-8")
        base = artifact.fallback_summary(text, uid)
        verdict = re.sub(r"\s+", " ", base["verdict_ru"].replace(BANNER, "")).strip()
        while len(verdict) > 320 and ". " in verdict:
            verdict = verdict.rsplit(". ", 1)[0] + "."
        nxt = registry.public_name(units[i + 1]) + "." if i + 1 < len(units) else "Исследование завершено."
        doc = {"unit": uid, "verdict_ru": verdict, "next_ru": nxt, "attention": "none", "written_at": "2026-11-01",
               "headline_numbers": [n for n in base["headline_numbers"] if n["ref"]][:3]}
        errs = schemas.errors(doc, "phase-summary")
        if errs:
            raise SystemExit(f"summary {uid}: {errs}")
        (d.ws.stage_dir(uid) / "summary.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n",
                                                          encoding="utf-8")


def build(target: Path = TARGET) -> Path:
    d = Demo(target)
    f0(d)
    f1c = f1(d)
    f2c = f2(d)
    f3(d, f1c, f2c)
    f4(d)
    f5c = f5(d)
    f6c = f6(d, f5c)
    f7c = f7(d, f6c)
    f8(d, f5c, f7c)
    problems: list[str] = []
    for unit in d.ws.units():
        render_html.render_unit(d.ws, unit, problems)
    render_html.render_final(d.ws, problems)
    write_summaries(d)
    from mros.render import artifact

    artifact.write(d.ws, problems)
    shutil.rmtree(d.tmp, ignore_errors=True)
    if problems:
        raise SystemExit("render problems: " + "; ".join(problems))
    return d.ws.root


if __name__ == "__main__":
    sys.stdout.write(f"{build(Path(sys.argv[1]) if len(sys.argv) > 1 else TARGET)}\n")
