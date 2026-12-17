import json

import yaml

from mros import schemas


def test_new_creates_full_layout(ws):
    for rel in ("config.yaml", "charter.md", "hypotheses.yaml", "STATE.md", "state.json", "evidence/sources.jsonl",
                "evidence/claims.jsonl", "evidence/calcs.jsonl", "evidence/snapshots", "field/kits", "final", "inputs"):
        assert (ws / rel).exists(), rel
    for i in range(9):
        assert (ws / "stages" / f"F{i}" / "findings").is_dir()
        assert (ws / "stages" / f"F{i}" / "data").is_dir()


def test_config_has_default_gate_thresholds(ws):
    cfg = yaml.safe_load((ws / "config.yaml").read_text(encoding="utf-8"))
    assert schemas.errors(cfg, "config") == []
    assert set(cfg["gates"]["thresholds"]) == {f"G{i}" for i in range(9)}
    assert {"metric": "ltv_to_cac", "op": ">=", "value": 3, "unit": "ratio"} in cfg["gates"]["thresholds"]["G7"]
    assert cfg["gates"]["autonomy"] == "auto_on_clear_pass"


def test_marketing_track_units_are_stages(run, tmp_path):
    code, _, err = run("new", "mk", "--track", "marketing", "--title", "MK", "--root", tmp_path)
    assert code == 0, err
    st = json.loads((tmp_path / "mk" / "state.json").read_text(encoding="utf-8"))
    assert [u["id"] for u in st["units"]][:3] == ["M-A1", "M-A2", "M-B3"]
    assert len(st["units"]) == 15


def test_new_refuses_existing_workspace(run, ws):
    code, _, err = run("new", "smoke", "--track", "e2e", "--title", "Again", "--root", ws.parent)
    assert code != 0 and "WS_EXISTS" in err


def test_bad_slug_rejected(run, tmp_path):
    code, _, err = run("new", "Bad Slug", "--track", "e2e", "--title", "x", "--root", tmp_path)
    assert code != 0 and "BAD_SLUG" in err


def test_state_rolls_events_and_stays_small(run, ws):
    for i in range(100):
        assert run("state", "event", ws, f"event number {i} " + "x" * 120)[0] == 0
    st = json.loads((ws / "state.json").read_text(encoding="utf-8"))
    assert len((ws / "state.json").read_bytes()) <= 8 * 1024
    assert len(st["events"]) <= 30
    assert st["events"][-1]["text"].startswith("event number 99")
    texts = [e["text"] for e in st["events"]]
    assert any(t.startswith("event number 70") for t in texts)  # last 30 kept verbatim
    assert st["events_folded"]["count"] >= 70
    assert schemas.errors(st, "state") == []


def test_state_set_and_status(run, ws):
    assert run("state", "set", ws, "--phase", "F0", "--status", "DONE", "--note", "charter ok")[0] == 0
    assert run("state", "set", ws, "--phase", "F1", "--status", "IN_PROGRESS")[0] == 0
    code, out, _ = run("status", ws, "--plain")
    assert code == 0
    assert "F1" in out and "IN_PROGRESS" in out and "current=F1" in out
    code, out, _ = run("status", ws)
    assert code == 0 and "Изучаем рынок по открытым источникам" in out and "▶ идёт" in out
    assert len(out.splitlines()) <= 40
    code, _, err = run("state", "set", ws, "--phase", "F9", "--status", "DONE")
    assert code != 0 and "UNKNOWN_UNIT" in err


def test_lock_roundtrip(run, ws):
    assert run("state", "lock", ws, "--phase", "F1")[0] == 0
    st = json.loads((ws / "state.json").read_text(encoding="utf-8"))
    assert st["lock"]["phase"] == "F1" and st["lock"]["session_driven"] is True
    assert run("state", "lock", ws, "--release")[0] == 0
    assert json.loads((ws / "state.json").read_text(encoding="utf-8"))["lock"] is None
