import json

import yaml

from mros import ledger

TRANSCRIPT = ("Интервьюер: Когда вы в последний раз обслуживали велосипед?\n"
              "Респондент: Прошлой весной. Трансмиссия износилась за два сезона, замена обошлась "
              "в 9 тысяч. Искал варианты на форумах и у знакомых, в итоге выбрал мастерскую у дома, хотя "
              "думал заменить детали сам. Решение принимал сам, платил я.\n") * 2


def _ws(run, tmp_path, synthetic=False):
    run("new", "f", "--track", "e2e", "--title", "Field", "--root", tmp_path)
    ws = tmp_path / "f"
    if synthetic:
        cfg = yaml.safe_load((ws / "config.yaml").read_text(encoding="utf-8"))
        cfg["synthetic"] = True
        (ws / "config.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    return ws


def test_interview_ingest_creates_human_source(run, tmp_path):
    ws = _ws(run, tmp_path)
    f = tmp_path / "t.md"
    f.write_text(TRANSCRIPT, encoding="utf-8")
    code, out, err = run("ingest", ws, "interview", f, "--segment", "курьеры", "--date", "2026-12-01",
                         "--respondent", "R01")
    assert code == 0, err
    iid, sid = out.split()
    assert iid == "I001" and (ws / "field" / "interviews" / "I001.md").exists()
    w = ledger.open_ws(ws)
    src = ledger.sources(w)[sid]
    assert src["retrieved_via"] == "human" and src["source_type"] == "field_interview"
    assert ledger.quote_in_snapshot(w, src, "замена обошлась в 9 тысяч")
    code, out, _ = run("ingest", ws, "interview", f, "--segment", "курьеры", "--date", "2026-12-02",
                       "--respondent", "R02")
    sid2 = out.split()[1]
    assert ledger.sources(w)[sid2]["domain"] != src["domain"]  # respondents are independent sources


def test_short_transcript_rejected(run, tmp_path):
    ws = _ws(run, tmp_path)
    f = tmp_path / "t.md"
    f.write_text("слишком коротко", encoding="utf-8")
    code, _, err = run("ingest", ws, "interview", f, "--segment", "s", "--date", "2026-12-01", "--respondent", "R")
    assert code != 0 and "TRANSCRIPT_TOO_SHORT" in err


CODEBOOK = {"name": "ua", "population": "владельцы частных домов", "sample_source": "панель",
            "bias_note": "панель моложе генеральной совокупности", "fielded": "2027-01",
            "columns": [{"name": "segment", "type": "categorical", "values": ["A", "B"]},
                        {"name": "problem_top3", "type": "categorical", "values": ["yes", "no"]},
                        {"name": "spend", "type": "numeric"}]}


def test_survey_ingest_and_missing_column(run, tmp_path):
    ws = _ws(run, tmp_path)
    cb = tmp_path / "cb.yaml"
    cb.write_text(yaml.safe_dump(CODEBOOK, allow_unicode=True), encoding="utf-8")
    good = tmp_path / "ua.csv"
    good.write_text("segment,problem_top3,spend\nA,yes,100\nB,no,50\n", encoding="utf-8")
    code, out, err = run("ingest", ws, "survey", good, "--codebook", cb)
    assert code == 0, err
    src = ledger.sources(ledger.open_ws(ws))[out.strip()]
    assert src["source_type"] == "field_survey" and src["retrieved_via"] == "human"
    bad = tmp_path / "bad.csv"
    bad.write_text("segment,spend\nA,100\n", encoding="utf-8")
    code, _, err = run("ingest", ws, "survey", bad, "--codebook", cb)
    assert code != 0 and "SURVEY_COLUMNS_MISSING" in err and "problem_top3" in err
    wrong = tmp_path / "wrong.csv"
    wrong.write_text("segment,problem_top3,spend\nC,yes,1\n", encoding="utf-8")
    code, _, err = run("ingest", ws, "survey", wrong, "--codebook", cb)
    assert code != 0 and "SURVEY_BAD_VALUES" in err


def test_experiment_ingest_creates_claims_at_declared_level(run, tmp_path):
    ws = _ws(run, tmp_path)
    card = {"id": "H07", "stage": "D7", "method": "smoke test", "date": "2027-03-15",
            "believed": "владельцы оставят заявку", "observed": "из 1200 посетителей 31 оставили заявку",
            "metrics": {"Посетители": 1200, "Заявки": 31}, "evidence_level": 3,
            "learned": "спрос есть", "decision": "меняем сообщение", "next_action_ru": "тест сообщения"}
    f = tmp_path / "card.json"
    f.write_text(json.dumps(card, ensure_ascii=False), encoding="utf-8")
    code, out, err = run("ingest", ws, "experiment", f)
    assert code == 0, err
    eid, *cids = out.split()
    assert eid == "E001" and len(cids) == 2
    claims = ledger.claims(ledger.open_ws(ws))
    assert all(claims[c]["evidence_level"] == 3 and claims[c]["phase"] == "F5" for c in cids)
    assert claims[cids[1]]["value"] == 31


def test_synthetic_flag_only_in_synthetic_workspace(run, tmp_path):
    ws = _ws(run, tmp_path)
    f = tmp_path / "t.md"
    f.write_text(TRANSCRIPT, encoding="utf-8")
    code, _, err = run("ingest", ws, "interview", f, "--segment", "s", "--date", "2026-12-01", "--respondent", "R",
                       "--synthetic")
    assert code != 0 and "SYNTHETIC_IN_REAL_WS" in err
