def test_f1_brief_is_compact_and_complete(run, ws):
    code, out, err = run("brief", ws, "F1", "--agent", "desk-researcher")
    assert code == 0, err
    assert len(out) <= 3000, len(out)
    for label in ("intent:", "inputs:", "process:", "output:", "budget:", "done:", "do_not:"):
        assert label in out, label
    assert out.startswith("# static context first")
    assert "snippet is a lead" in out and "untrusted" in out and "never fabricate" in out
    code, full, _ = run("brief", ws, "F1", "--agent", "desk-researcher", "--full")
    assert code == 0 and "mros source add" in full and len(full) > len(out)


def test_brief_uses_plan_question_and_focus_stage(run, ws):
    (ws / "stages" / "F1" / "plan.md").write_text(
        "# План\n\n- Q01: Каков объём продаж велосипедов в шт. за 2025 год?\n- Q02: Кто основные производители?\n",
        encoding="utf-8")
    code, out, _ = run("brief", ws, "F1", "--question", "Q01", "--stage", "M-B5", "--agent", "quant-modeler")
    assert code == 0
    assert "Каков объём продаж велосипедов" in out
    assert "M-B5 tasks:" in out and "Bottom-up" in out
    assert "findings/Q01.json" in out
    assert len(out) <= 3000


def test_brief_for_every_phase_stays_under_cap(run, ws):
    for i in range(9):
        code, out, _ = run("brief", ws, f"F{i}")
        assert code == 0 and len(out) <= 3000, f"F{i}: {len(out)}"
