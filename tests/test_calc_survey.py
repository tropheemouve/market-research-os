import pytest

from calc_helpers import run, run_fixture
from mros.console import CliError


def test_sample_size_table():
    rows = run_fixture("sample_size")["result"]["rows"]
    assert [r["n"] for r in rows] == [97, 196, 385, 1068]


def test_margin_of_error_200():
    r = run_fixture("margin_of_error")["result"]
    assert r["e_pp"] == pytest.approx(6.93, abs=0.01)


def test_wilson_interval():
    r = run_fixture("proportion_ci")["result"]
    assert r["share"] == pytest.approx(0.3)
    assert r["ci_low"] < 0.3 < r["ci_high"]
    assert r["ci_low"] == pytest.approx(0.2416, abs=0.001)


def test_crosstab_small_group_warning():
    out = run_fixture("crosstab")
    assert out["result"]["columns"] == {"A": 4, "B": 4}
    assert any(w.startswith("VERY_SMALL_GROUP") for w in out["warnings"])
    a_yes = next(r for r in out["result"]["table"] if r["row"] == "yes")["cells"]["A"]
    assert a_yes["n"] == 3 and a_yes["share"] == pytest.approx(0.75)


def test_maxdiff_scores():
    items = run_fixture("maxdiff_counts")["result"]["items"]
    assert items[0]["item"] == "вид" and items[0]["score"] == pytest.approx(2 / 3, abs=1e-6)
    assert next(i for i in items if i["item"] == "срок")["score"] == pytest.approx(-1.0)


def test_kano_categories():
    feats = {f["feature"]: f["category"] for f in run_fixture("kano")["result"]["features"]}
    assert feats == {"3D-визуализация": "A", "гарантия 15 лет": "M"}


def test_kano_rejects_unknown_answer():
    with pytest.raises(CliError):
        run("kano", {"rows": [{"feature": "x", "functional": "love", "dysfunctional": "neutral"}]})


def test_ab_test_known_answer():
    from calc_helpers import run as calc_run

    r = calc_run("ab_test", {"conversions_a": 40, "visitors_a": 1000, "conversions_b": 70, "visitors_b": 1000})["result"]
    # pooled p = 0.055, se = sqrt(0.055·0.945·0.002) = 0.010196, z = 0.03/0.010196 = 2.942, p ≈ 0.00326
    assert abs(r["z"] - 2.942) < 0.01 and abs(r["p_value"] - 0.00326) < 0.0002
    assert r["significant"] is True and r["winner"] == "b" and r["diff_ci"][0] > 0


def test_ab_test_not_significant_and_small_counts_warn():
    from calc_helpers import run as calc_run

    out = calc_run("ab_test", {"conversions_a": 3, "visitors_a": 50, "conversions_b": 4, "visitors_b": 50})
    assert out["result"]["significant"] is False and out["result"]["winner"] is None
    assert any("SMALL_COUNTS" in w for w in out["warnings"])
