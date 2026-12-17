import pytest

from calc_helpers import run, run_fixture


def test_van_westendorp_known_intersections():
    r = run_fixture("van_westendorp")["result"]
    assert r["OPP"] == pytest.approx(448, abs=1)
    assert r["IPP"] == pytest.approx(448, abs=1)
    assert r["PMC"] == pytest.approx(350, abs=1)
    assert r["PME"] == pytest.approx(546, abs=1)
    assert r["range"] == [r["PMC"], r["PME"]]
    assert r["n"] == 100


def test_van_westendorp_flags_inconsistent_and_small():
    out = run("van_westendorp", {"rows": [{"too_cheap": 500, "cheap": 100, "expensive": 300, "too_expensive": 400},
                                          {"too_cheap": 100, "cheap": 200, "expensive": 300, "too_expensive": 400}]})
    assert any(w.startswith("INCONSISTENT_RESPONSES") for w in out["warnings"])
    assert any(w.startswith("SMALL_SAMPLE") for w in out["warnings"])


def test_gabor_granger_revenue_max():
    r = run_fixture("gabor_granger")["result"]
    assert r["revenue_max_price"] == 1500
    assert r["curve"][1]["revenue_index"] == pytest.approx(750)
