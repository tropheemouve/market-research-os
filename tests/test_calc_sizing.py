import pytest

from calc_helpers import run, run_fixture
from mros.console import CliError


def test_top_down_preserves_claim_refs():
    out = run_fixture("top_down")
    assert out["result"]["value"] == pytest.approx(61300 * 0.5 * 0.1)
    assert out["input_claims"] == ["C0001"]
    assert out["inputs"]["base"] == {"value": 61300, "claim": "C0001"}


def test_bottom_up_formula():
    r = run_fixture("bottom_up")["result"]
    assert r["customers"] == 30000 and r["value"] == pytest.approx(30000 * 1500000)


def test_supply_side_tail_share():
    assert run_fixture("supply_side")["result"]["value"] == pytest.approx(200)


def test_triangulate_divergent_and_consistent():
    r = run_fixture("triangulate")["result"]
    assert r["ratio"] == pytest.approx(4.0) and r["flag"] == "DIVERGENT"
    r2 = run("triangulate", {"values": [{"name": "a", "value": 100}, {"name": "b", "value": 150},
                                        {"name": "c", "value": 180}]})["result"]
    assert r2["flag"] == "CONSISTENT"
    r3 = run("triangulate", {"values": [{"name": "a", "value": 100}, {"name": "b", "value": 250}]})["result"]
    assert r3["flag"] == "CHECK"


def test_tam_sam_som_capacity_and_round_share_warning():
    r = run_fixture("tam_sam_som")["result"]
    assert r["sam"] == pytest.approx(4e8) and r["som"] == pytest.approx(3 * 20 * 3 * 1.5e6) and r["som_basis"] == "capacity"
    out = run("tam_sam_som", {"tam": 1e9, "sam_filters": [], "som_share": 0.01})
    assert any(w.startswith("ROUND_SHARE_WITHOUT_CAPACITY") for w in out["warnings"])


def test_cagr():
    assert run_fixture("cagr")["result"]["cagr"] == pytest.approx(1.5 ** (1 / 5) - 1, abs=1e-6)


def test_sensitivity_sorted_by_spread():
    r = run_fixture("sensitivity")["result"]
    spreads = [row["spread"] for row in r["rows"]]
    assert spreads == sorted(spreads, reverse=True)
    assert r["top_drivers"][0] in {"p", "price"}


def test_bad_share_rejected():
    with pytest.raises(CliError):
        run("bottom_up", {"N": 10, "p": 1.5, "f": 1, "price": 1})
