import pytest

from calc_helpers import run, run_fixture


def test_unit_economics():
    out = run_fixture("unit_economics")
    r = out["result"]
    assert r["cac"] == 50000 and r["ltv"] == pytest.approx(160000)
    assert r["ltv_to_cac"] == pytest.approx(3.2) and r["cac_payback_months"] == pytest.approx(6.25)
    assert any(w.startswith("RETENTION_ASSUMED") for w in out["warnings"])


def test_atar():
    r = run_fixture("atar")["result"]
    assert r["triers"] == pytest.approx(1500) and r["repeaters"] == pytest.approx(600)
    assert r["revenue"] == pytest.approx(1_200_000)


def test_bass_first_period():
    r = run_fixture("bass")["result"]
    assert r["periods"][0]["new"] == pytest.approx(30.0, abs=0.01)
    assert r["periods"][-1]["cumulative"] <= 1000


def test_cohort_forecast():
    r = run_fixture("cohort_forecast")["result"]
    assert r["months"][0]["active"] == pytest.approx(12)
    assert r["months"][1]["active"] == pytest.approx(12 * 0.8 + 14)


def test_scenarios_and_uniform_uplift_warning():
    out = run_fixture("scenarios")
    assert set(out["result"]["scenarios"]) == {"pessimistic", "base", "optimistic"}
    assert out["result"]["scenarios"]["base"]["result"]["value"] == pytest.approx(30000 * 1500000)
    assert not any("UNIFORM_UPLIFT" in w for w in out["warnings"])
    base = {"N": 100000, "p": 0.3, "f": 1, "price": 1500000}
    bad = run("scenarios", {"target": "bottom_up", "base": base,
                            "scenarios": {"optimistic": {"N": 120000, "p": 0.36, "price": 1800000}}})
    assert any("UNIFORM_UPLIFT_SCENARIO" in w for w in bad["warnings"])


def test_breakeven_arpu():
    r = run_fixture("breakeven")["result"]
    assert r["value"] == pytest.approx(6250, abs=0.01)
