import json
import re
import shutil
from pathlib import Path

import pytest
import yaml

from mros import registry
from test_checks import GOOD, check

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples" / "demo-synthetic"


@pytest.fixture
def demo(tmp_path):
    dst = tmp_path / "demo"
    shutil.copytree(DEMO, dst)
    return dst


@pytest.fixture
def good(tmp_path):
    dst = tmp_path / "good"
    shutil.copytree(GOOD, dst)
    return dst


def render(run, ws):
    code, out, err = run("render", ws)
    assert code == 0, err
    return (ws / "index.html").read_text(encoding="utf-8")


def sections(html):
    html = html.replace("\u00a0", " ")
    return {m.group(1): m.group(2) for m in
            re.finditer(r'<section class="stage[^"]*" id="(f\d)">(.*?)</section>', html, re.S)}


def test_demo_artifact_is_one_file_with_nine_stage_sections(run, demo):
    html = render(run, demo)
    assert "<script src" not in html and len(html.encode("utf-8")) < 2 * 1024 * 1024
    assert "<nav" in html and "<main>" in html and "by Mindhalla" in html
    for i in range(9):
        assert registry.public_name(f"F{i}") in html
    assert html.count('<ol class="stepper"') == 1 and html.count("<li class=\"done\">") == 8 and html.count('<li class="done assumed">') == 1
    secs = sections(html)
    assert sorted(secs) == [f"f{i}" for i in range(9)]
    for sid, sec in secs.items():
        head = sec.split('<details class="more">')[0]
        assert 'class="verdict"' in sec and "<details" in sec and 'class="gate"' in sec, sid
        assert head.count("<svg data-chart") >= 1, sid
    assert "Исследование завершено" in html


def test_summary_json_drives_the_header_and_fallback_works(run, demo):
    claim = next(c for c in (json.loads(x) for x in (demo / "evidence" / "claims.jsonl").read_text(
        encoding="utf-8").splitlines()) if c["phase"] == "F1")
    (demo / "stages" / "F1" / "summary.json").write_text(json.dumps({
        "unit": "F1", "verdict_ru": "Рынок открыт, сегмент узкий.", "next_ru": "Говорим с клиниками.",
        "attention": "none", "headline_numbers": [{"value": "4 200", "label_ru": "частных клиник", "ref": claim["id"]}]},
        ensure_ascii=False), encoding="utf-8")
    sec = sections(render(run, demo))["f1"]
    assert "Рынок открыт, сегмент узкий." in sec and "частных клиник" in sec and "Говорим с клиниками." in sec
    (demo / "stages" / "F1" / "summary.json").unlink()
    sec = sections(render(run, demo))["f1"]
    assert "Рынок открыт" in sec


def test_summary_checks(good):
    path = good / "stages" / "F1" / "summary.json"
    code, out = check(good, "--phase", "F1", "--only", "structure")
    assert "WARNING SUMMARY_MISSING" in out
    path.write_text(json.dumps({"unit": "F1", "verdict_ru": "коротко"}), encoding="utf-8")
    code, out = check(good, "--phase", "F1", "--only", "structure")
    assert code == 1 and "SUMMARY_INVALID" in out
    path.write_text(json.dumps({"unit": "F1", "verdict_ru": "Вывод этапа для проверки.", "next_ru": "дальше",
                                "attention": "none",
                                "headline_numbers": [{"value": "1", "label_ru": "нет такого", "ref": "C9999"}]},
                               ensure_ascii=False), encoding="utf-8")
    code, out = check(good, "--phase", "F1", "--only", "structure")
    assert code == 1 and "SUMMARY_REF_UNRESOLVED" in out


def test_gate_pending_shows_decision_buttons_and_fallback(run, good):
    html = render(run, good)
    outcomes = registry.load().phase("F1")["gate"]["outcomes"]
    for o in outcomes:
        assert f'data-decision="{o}" data-unit="F1"' in html, o
    assert "Нужно ваше решение" in html and "Не закрыт ли рынок" in html
    assert "/research-gate good F1 advance" in html and "data-note" in html
    assert "нужно решение на контрольной точке 1" in html


def test_awaiting_field_data_shows_inbox_and_ingest(run, good):
    st = json.loads((good / "state.json").read_text(encoding="utf-8"))
    st["units"][1]["status"] = "DONE"
    st["units"][2]["status"] = "AWAITING_FIELD_DATA"
    (good / "state.json").write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
    html = render(run, good)
    assert "Ждём полевые данные" in html and "field/inbox/" in html
    assert "/research-ingest good F2" in html and 'data-decision="field-ready"' in html


def test_theme_switch(run, good):
    assert "--bg:#F7F5F0" in render(run, good)
    cfg = yaml.safe_load((good / "config.yaml").read_text(encoding="utf-8"))
    cfg["theme"] = "forest"
    (good / "config.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")
    html = render(run, good)
    assert "--bg:#FFFFFF" in html and "--hero:#1D4A3E" in html and 'data-theme="forest"' in html


def test_stage_html_flag_keeps_legacy_reports(run, demo):
    for f in demo.glob("stages/*/report.html"):
        f.unlink()
    code, _, err = run("render", demo, "--stage-html")
    assert code == 0, err
    assert len(list(demo.glob("stages/*/report.html"))) == 9


def test_fresh_workspace_renders_an_empty_state(run, ws):
    html = render(run, ws)
    assert "Исследование только начинается" in html and "Ставим вопрос" in html
    assert "Этап 1 из 9" in html


def test_fallback_keeps_decimal_commas_and_reads_colon_bullets():
    from mros.render.artifact import fallback_summary

    text = ("## Вывод\n\nИтог.\n\n## Ключевые числа\n\n- Гипотез в работе: 12, из них 8 — первоочередные [C0001].\n"
            "- Клиники 3–5 кресел: проблема в топ-3 — 78,6 % [C0043].\n- Рынок — 2,4 млрд ₽, одна оценка [C0003].\n")
    nums = fallback_summary(text, "F0")["headline_numbers"]
    assert [(n["value"], n["ref"]) for n in nums] == [("12", "C0001"), ("78,6 %", "C0043"), ("2,4 млрд ₽", "C0003")]
    assert nums[0]["label_ru"] == "Гипотез в работе"


def test_inline_chart_json_survives_ref_linking(run, demo):
    from mros.render.html import _link_refs

    raw = '<p>[C0001]</p><script type="application/json">{"s":"[K0013]"}</script><code>[C0002]</code>'
    assert _link_refs(raw) == ('<p><sup class="ref"><a href="#c0001">C0001</a></sup></p>'
                               '<script type="application/json">{"s":"[K0013]"}</script><code>[C0002]</code>')
    spec = json.loads((demo / "stages" / "F1" / "data" / "tam.json").read_text(encoding="utf-8"))
    spec["subtitle"] = spec.get("subtitle", "") + " [C0002]"
    (demo / "stages" / "F1" / "data" / "tam.json").write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    html = render(run, demo)
    blobs = re.findall(r'<script type="application/json"[^>]*>(.*?)</script>', html, re.S)
    assert blobs and all(json.loads(b) for b in blobs)


def test_render_is_deterministic_and_dated_by_the_last_change(run, good):
    st = json.loads((good / "state.json").read_text(encoding="utf-8"))
    st["last_update"] = "2027-01-15T09:00:00"  # later than every event in the fixture
    (good / "state.json").write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
    first = render(run, good)
    assert first == render(run, good)
    assert "15\u00a0января\u00a02027" in first
