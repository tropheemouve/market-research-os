import json

import pytest

from calc_helpers import FIX, run, run_fixture
from mros import calc

CRIT = ["demand_evidence", "problem_acuity", "beachhead_size", "competitive_intensity", "channel_cac",
        "unit_economics", "team_fit", "problem_frequency", "market_growth", "regulatory_risk"]


def scores(values):
    return {c: {"score": v, "evidence": ["C0001"]} for c, v in zip(CRIT, values, strict=True)}


def test_scorecard_extremes():
    assert run("scorecard", {"scores": scores([5] * 10)})["result"]["total"] == pytest.approx(100)
    low = run("scorecard", {"scores": scores([1] * 10)})["result"]
    assert low["total"] == pytest.approx(20) and low["verdict"] == "kill"


def test_scorecard_mixed_hand_computed():
    r = run("scorecard", {"scores": scores([4, 5, 3, 2, 3, 3, 4, 5, 2, 4])})["result"]
    # 20·4/5 + 15·5/5 + 10·3/5 + 10·2/5 + 10·3/5 + 10·3/5 + 10·4/5 + 5·5/5 + 5·2/5 + 5·4/5 = 72
    assert r["total"] == pytest.approx(72) and r["verdict"] == "go"


def test_stop_rule_demand_after_f5_kills():
    vals = [1] + [5] * 9
    r = run("scorecard", {"scores": scores(vals), "phases_completed": ["F0", "F1", "F2", "F3", "F4", "F5"]})["result"]
    assert r["total"] == pytest.approx(84)
    assert r["verdict"] == "kill" and r["stop_rules_triggered"] == ["no_demand_after_f5"]
    before = run("scorecard", {"scores": scores(vals), "phases_completed": ["F0", "F1"]})["result"]
    assert before["verdict"] == "go"


def test_assumption_map_orders_test_first():
    r = run_fixture("assumption_map")["result"]
    assert r["test_first"] == ["H01"]
    assert r["hypotheses"][0]["id"] == "H01"


def test_gate_check_outcomes():
    r = run_fixture("gate_check")["result"]
    by = {c["metric"]: c["outcome"] for c in r["criteria"]}
    assert by["share_interviews_problem_top3"] == "pass"
    assert by["interviews_per_segment"] == "borderline"  # exactly at threshold → within ±10%
    assert r["outcome"] == "borderline"
    fail = run("gate_check", {"thresholds": [{"metric": "x", "op": ">=", "value": 0.6}],
                              "measured": {"x": 0.4}})["result"]
    assert fail["outcome"] == "fail"
    missing = run("gate_check", {"thresholds": [{"metric": "x", "op": ">=", "value": 1}], "measured": {}})
    assert missing["result"]["outcome"] == "fail"


def test_every_calculator_honours_output_contract():
    assert len(calc.REGISTRY) >= 20
    for name in calc.REGISTRY:
        out = run_fixture(name)
        for key in ("calc_id", "name", "inputs", "input_claims", "formula", "result", "warnings"):
            assert key in out, (name, key)
        assert out["formula"], name
        raw = json.loads((FIX / f"{name}.json").read_text(encoding="utf-8"))
        assert out["inputs"] == raw, name


def test_every_calculator_output_validates_against_schema():
    from mros import schemas

    for name in calc.REGISTRY:
        assert schemas.errors(run_fixture(name), "calc") == [], name


def test_weighted_score_ranks_options():
    r = run_fixture("weighted_score")["result"]
    assert r["options"][0]["name"] == "Премиум" and r["options"][0]["score"] == pytest.approx(3.6)
    assert r["options"][1]["score"] == pytest.approx(3.2)
