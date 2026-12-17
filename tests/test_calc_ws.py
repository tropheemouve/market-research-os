import json

from calc_helpers import FIX


def test_ws_registration_and_unknown_claim(run, ws, tmp_path):
    page = tmp_path / "p.md"
    page.write_text("Продажи составили 61,3 тыс. шт. за январь–август 2026 года.", encoding="utf-8")
    run("source", "add", ws, "--url", "https://stat.example.gov.ru/x", "--title", "t", "--publisher", "Статслужба (пример)",
        "--type", "official_stat", "--tier", "primary", "--snapshot-file", page)
    code, out, err = run("claim", "add", ws, "--phase", "F1", "--statement", "Продажи велосипедов 61,3 тыс. шт.",
                         "--kind", "fact", "--level", "2", "--quote", "S0001::составили 61,3 тыс. шт.",
                         "--value", "61300", "--unit", "шт.")
    assert code == 0, err
    code, out, err = run("calc", "top_down", "--in", FIX / "top_down.json", "--ws", ws, "--phase", "F1")
    assert code == 0, err
    result = json.loads(out)
    assert result["calc_id"] == "K0001"
    rec = json.loads((ws / "evidence" / "calcs.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert rec["calc_id"] == "K0001" and rec["input_claims"] == ["C0001"]
    assert (ws / rec["output_file"]).exists()
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"base": {"value": 1, "claim": "C0999"}, "filters": []}), encoding="utf-8")
    code, _, err = run("calc", "top_down", "--in", bad, "--ws", ws, "--phase", "F1")
    assert code == 4 and "UNKNOWN_CLAIM" in err
    code, _, err = run("claim", "add", ws, "--phase", "F1", "--statement", "Целевой рынок 3 млн м²",
                       "--kind", "derived", "--level", "1", "--derived-from", "K0001", "--value", "3065000")
    assert code == 0, err
