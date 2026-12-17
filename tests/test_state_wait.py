import json
import shutil
import threading
import time

import pytest

from mros import state
from mros.workspace import open_ws
from test_checks import GOOD


@pytest.fixture
def ws(tmp_path):
    dst = tmp_path / "good"
    shutil.copytree(GOOD, dst)
    return open_ws(dst)


def unit(ws, uid):
    return state.unit(state.load(ws), uid)


def test_advance_writes_decision_gate_line_and_bumps_last_update(run, ws, monkeypatch):
    monkeypatch.setenv("MROS_NOW", "2026-11-02T10:00:00")
    before = state.load(ws).get("last_update")
    code, out, err = run("state", "decide", ws.root, "--unit", "F1", "--decision", "advance", "--note", "ок")
    assert code == 0, err
    assert "DECISION F1 advance → DONE" in out and unit(ws, "F1")["status"] == "DONE"
    rec = json.loads((ws.stage_dir("F1") / "decision.json").read_text(encoding="utf-8"))
    assert rec["via"] == "cli" and rec["note"] == "ок"
    gate = (ws.stage_dir("F1") / "gate.md").read_text(encoding="utf-8")
    assert "Решение: advance" in gate and "решение «дальше» — ок" in gate
    assert state.load(ws)["last_update"] != before


def test_repeat_stop_pivot_and_field_ready(ws):
    state.decide(ws, "F1", "repeat", "добрать источники")
    assert unit(ws, "F1")["status"] == "IN_PROGRESS"
    state.set_status(ws, "F1", "GATE_PENDING")
    state.decide(ws, "F1", "stop")
    assert unit(ws, "F1")["status"] == "DONE" and unit(ws, "F1")["note"].startswith("стоп")
    state.set_status(ws, "F2", "GATE_PENDING")
    state.decide(ws, "F2", "pivot", "другой сегмент")
    assert unit(ws, "F2")["status"] == "DONE" and "pivot → F1" in unit(ws, "F2")["note"]
    assert unit(ws, "F1")["status"] == "IN_PROGRESS"
    state.set_status(ws, "F3", "AWAITING_FIELD_DATA")
    state.decide(ws, "F3", "field-ready")
    assert unit(ws, "F3")["field_ready"] is True and unit(ws, "F3")["status"] == "AWAITING_FIELD_DATA"


def test_unknown_decision_is_refused(run, ws):
    from mros.console import CliError

    with pytest.raises(SystemExit) as exc:
        run("state", "decide", ws.root, "--unit", "F1", "--decision", "launch")
    assert exc.value.code == 2
    with pytest.raises(CliError, match="BAD_DECISION|decision must be"):
        state.decide(ws, "F1", "launch")
    assert unit(ws, "F1")["status"] == "GATE_PENDING"


def test_wait_returns_soon_after_a_decision(ws):
    def later():
        time.sleep(0.5)
        state.decide(ws, "F1", "advance", "из потока", via="serve")

    threading.Thread(target=later).start()
    t0 = time.monotonic()
    got = state.wait(ws, "F1", timeout=5, poll=0.1)
    elapsed = time.monotonic() - t0
    assert got["decision"] == "advance" and got["note"] == "из потока"
    assert 0.4 < elapsed < 2.0, elapsed


def test_wait_cli_prints_decision_and_times_out(run, ws):
    threading.Timer(0.4, lambda: state.decide(ws, "F1", "advance", "ok")).start()
    code, out, _ = run("state", "wait", ws.root, "--unit", "F1", "--timeout", "5", "--poll", "0.1")
    assert code == 0 and out.startswith("DECISION F1 advance")
    state.set_status(ws, "F2", "GATE_PENDING")
    t0 = time.monotonic()
    code, out, _ = run("state", "wait", ws.root, "--unit", "F2", "--timeout", "1", "--poll", "0.1")
    assert code == 3 and "нет за 1" in out and time.monotonic() - t0 < 2.5


def test_wait_sees_field_ready_set_later_only(ws):
    state.set_status(ws, "F2", "AWAITING_FIELD_DATA")
    threading.Timer(0.3, lambda: state.decide(ws, "F2", "field-ready")).start()
    got = state.wait(ws, "F2", timeout=3, poll=0.1)
    assert got["decision"] == "field-ready"
    assert state.wait(ws, "F2", timeout=0.5, poll=0.1) is None
