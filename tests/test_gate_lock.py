"""Stage-gate: thresholds and kill criteria are written before data and frozen after the framing stage."""

import json
import shutil

import pytest
import yaml

from calc_helpers import run as calc_run
from mros import schemas
from test_checks import GOOD, check


@pytest.fixture
def good_ws(tmp_path):
    dst = tmp_path / "good"
    shutil.copytree(GOOD, dst)
    return dst


def _lock_ws(run, ws):
    assert run("state", "set", ws, "--phase", "F0", "--status", "DONE")[0] == 0
    return ws / "stages" / "F0" / "thresholds.lock.json"


def test_f0_done_writes_lock_once(run, ws):
    lock = _lock_ws(run, ws)
    data = json.loads(lock.read_text(encoding="utf-8"))
    assert set(data["gates"]) == {f"G{i}" for i in range(9)} and data["unit"] == "F0"
    first = lock.read_text(encoding="utf-8")
    run("state", "set", ws, "--phase", "F0", "--status", "IN_PROGRESS")
    run("state", "set", ws, "--phase", "F0", "--status", "DONE")
    assert lock.read_text(encoding="utf-8") == first


def _bump_g2(ws, log=False):
    path = ws / "config.yaml"
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    cfg["gates"]["thresholds"]["G2"][0]["value"] = 0.4
    if log:
        cfg["gates"]["threshold_changes"] = [{"gate": "G2", "date": "2026-11-20", "reason": "заказчик снизил порог"}]
    assert schemas.errors(cfg, "config") == []
    path.write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")


def test_changed_thresholds_after_f0_are_an_error(run, ws):
    _lock_ws(run, ws)
    _bump_g2(ws)
    code, out = check(ws, "--only", "gate")
    assert code == 1 and "THRESHOLDS_CHANGED_AFTER_F0" in out and "G2" in out


def test_logged_change_is_a_warning(run, ws):
    _lock_ws(run, ws)
    _bump_g2(ws, log=True)
    _, out = check(ws, "--only", "gate")
    assert "WARNING THRESHOLDS_CHANGED_AFTER_F0" in out and "ERROR THRESHOLDS_CHANGED_AFTER_F0" not in out


def test_kill_criterion_forces_fail():
    inputs = {"gate": "G2", "thresholds": [{"metric": "share_top3", "op": ">=", "value": 0.6}],
              "measured": {"share_top3": {"value": 0.8}, "cac_share": {"value": 0.4}},
              "kill_criteria": [{"id": "KC1", "metric": "cac_share", "op": ">", "value": 0.3, "action": "stop",
                                 "text_ru": "CAC больше 30 % чека"},
                                {"id": "KC2", "metric": "not_measured", "op": ">", "value": 0, "action": "pivot",
                                 "text_ru": "не измерено"}]}
    out = calc_run("gate_check", inputs)
    assert out["result"]["criteria"][0]["outcome"] == "pass"
    assert out["result"]["outcome"] == "fail"
    assert [k["id"] for k in out["result"]["kill_criteria_tripped"]] == ["KC1"]
    assert any("KILL_CRITERIA_TRIPPED" in w for w in out["warnings"])


def test_untripped_kill_criterion_keeps_pass():
    inputs = {"thresholds": [{"metric": "m", "op": ">=", "value": 1}], "measured": {"m": 5, "cac_share": 0.1},
              "kill_criteria": [{"id": "KC1", "metric": "cac_share", "op": ">", "value": 0.3, "action": "stop",
                                 "text_ru": "CAC больше 30 % чека"}]}
    out = calc_run("gate_check", inputs)["result"]
    assert out["outcome"] == "pass" and "kill_criteria_tripped" not in out


def test_config_accepts_text_and_structured_kill_criteria(ws):
    cfg = yaml.safe_load((ws / "config.yaml").read_text(encoding="utf-8"))
    cfg["kill_criteria"] = ["свободный текст", {"id": "KC1", "metric": "ltv_to_cac", "op": "<", "value": 1,
                                                "action": "stop", "text_ru": "LTV/CAC ниже 1"}]
    assert schemas.errors(cfg, "config") == []
    cfg["kill_criteria"][1]["action"] = "maybe"
    assert schemas.errors(cfg, "config")


def test_tripped_kill_criterion_must_be_reported_in_gate_md(good_ws):
    good = good_ws
    calcs = good / "evidence" / "calcs.jsonl"
    recs = [json.loads(x) for x in calcs.read_text(encoding="utf-8").splitlines()]
    gate = next(r for r in recs if r["name"] == "gate_check")
    gate["result"]["kill_criteria_tripped"] = [{"id": "KC1", "metric": "m", "value": 1, "action": "stop",
                                               "text_ru": "x"}]
    gate["result"]["outcome"] = "fail"
    calcs.write_text("\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in recs) + "\n",
                     encoding="utf-8")
    gmd = good / "stages" / "F1" / "gate.md"
    gmd.write_text(gmd.read_text(encoding="utf-8").replace("Исход: pass", "Исход: fail"), encoding="utf-8")
    code, out = check(good, "--phase", "F1", "--only", "gate")
    assert code == 1 and "KILL_CRITERIA_NOT_REPORTED" in out
    gmd.write_text(gmd.read_text(encoding="utf-8").replace("Исход: fail", "Kill-критерии: сработал KC1 → stop\nИсход: fail"),
                   encoding="utf-8")
    code, out = check(good, "--phase", "F1", "--only", "gate")
    assert "KILL_CRITERIA_NOT_REPORTED" not in out
