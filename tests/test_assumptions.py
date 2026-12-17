"""Field stages can be skipped or modelled on labelled assumptions; checks keep that honest; the page shows it."""
import json
import shutil
from pathlib import Path

import pytest

from mros import state
from mros.console import CliError
from mros.workspace import open_ws
from test_checks import GOOD, check

DEMO = Path(__file__).resolve().parents[1] / "examples" / "demo-synthetic"


@pytest.fixture
def good(tmp_path):
    dst = tmp_path / "good"
    shutil.copytree(GOOD, dst)
    return open_ws(dst)


@pytest.fixture
def demo(tmp_path):
    dst = tmp_path / "demo"
    shutil.copytree(DEMO, dst)
    return dst


def unit(ws, uid):
    return state.unit(state.load(ws), uid)


def test_skip_and_assume_only_at_field_stages(good):
    state.set_status(good, "F2", "AWAITING_FIELD_DATA")
    state.decide(good, "F2", "skip", "нет бюджета на интервью")
    u = unit(good, "F2")
    assert u["status"] == "SKIPPED" and u["basis"] == "skipped" and "нет бюджета" in u["note"]
    assert json.loads((good.stage_dir("F2") / "decision.json").read_text(encoding="utf-8"))["decision"] == "skip"
    state.decide(good, "F3", "assume")
    assert unit(good, "F3")["status"] == "IN_PROGRESS" and unit(good, "F3")["basis"] == "assumptions"
    with pytest.raises(CliError, match="BAD_DECISION"):
        state.decide(good, "F1", "skip")  # desk stage: nothing to replace
    with pytest.raises(CliError, match="BAD_DECISION"):
        state.decide(good, "F8", "assume")


def set_basis(ws_path, **bases):
    st = json.loads((ws_path / "state.json").read_text(encoding="utf-8"))
    for u in st["units"]:
        if u["id"] in bases:
            u["basis"] = bases[u["id"]]
            if bases[u["id"]] == "skipped":
                u["status"] = "SKIPPED"
    (ws_path / "state.json").write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")


def test_checks_catch_a_passed_unlabelled_assumed_stage_and_a_silent_final(demo):
    code, out = check(demo, "--only", "field")
    assert code == 0, out  # the demo's F3 is modelled on assumptions and labelled as such
    set_basis(demo, F5="assumptions")  # F5 has real (synthetic) field evidence and a «pass»
    code, out = check(demo, "--only", "field")
    assert code == 1
    for rule in ("ASSUMED_STAGE_PASS", "ASSUMED_STAGE_UNLABELLED", "ASSUMED_STAGE_EVIDENCE_LEVEL",
                 "DECISION_ON_ASSUMPTIONS_UNDISCLOSED"):
        assert rule in out, rule


def test_page_shows_assumed_and_skipped_stages(run, demo):
    set_basis(demo, F6="skipped")
    code, _, err = run("render", demo)
    assert code == 0, err
    html = (demo / "index.html").read_text(encoding="utf-8").replace(" ", " ")
    assert "Этап на допущениях." in html and 'class="skipnote"' in html and "Этап пропущен" in html
    assert "<b>1</b> этап на допущениях" in html and "<b>1</b> этап пропущен" in html  # demo F3 + F6 here
    assert 'class="done assumed"' in html and 'class="skipped"' in html


def test_field_attention_offers_assume_and_skip(run, good):
    st = json.loads((good.root / "state.json").read_text(encoding="utf-8"))
    st["units"][1]["status"] = "DONE"
    st["units"][2]["status"] = "AWAITING_FIELD_DATA"
    (good.root / "state.json").write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
    run("render", good.root)
    html = (good.root / "index.html").read_text(encoding="utf-8")
    assert 'data-decision="assume" data-unit="F2"' in html and 'data-decision="skip" data-unit="F2"' in html


def test_gate_table_uses_plain_metric_names(run, good):
    run("render", good.root)
    html = (good.root / "index.html").read_text(encoding="utf-8")
    assert "<td>blocking_factors</td>" not in html and "Норм и запретов" in html
