"""Ways to fool the evidence rules that once worked. Each test is a trick that must stay closed."""

import http.client
import json
import shutil
import threading

import pytest

from mros import calc, fetch, ledger, quantities, serve, state, workspace
from mros.checks.numbers import parse_numbers
from mros.console import CliError
from mros.render import artifact
from mros.render.html import ref_link
from mros.workspace import open_ws
from test_checks import GOOD

PAGE = "В регионе работает 1 200 мастерских. Средний чек — 3 500 рублей. Из пятнадцати опрошенных десять чинят велосипеды сами."


@pytest.fixture
def ws(tmp_path):
    return workspace.create("guard", "e2e", "Проверка", root=tmp_path)


@pytest.fixture
def good(tmp_path):
    shutil.copytree(GOOD, tmp_path / "good")
    return open_ws(tmp_path / "good")


def source(ws, url="https://a.example.org/1", text=PAGE, **kw):
    return ledger.add_source(ws, url=url, title="t", publisher="p", source_type="industry_report", tier="secondary",
                             snapshot=text, phase="F1", via="webfetch", **kw)[0]


def claim(ws, sid, quote, value=None, **kw):
    kw = {"kind": "fact", "level": 2, "phase": "F1", "statement": "Утверждение", **kw}
    return ledger.add_claim(ws, quotes=[{"source_id": sid, "text": quote}], value=value, **kw)


def stdin(monkeypatch, text):
    import io

    monkeypatch.setattr("sys.stdin", io.StringIO(text))


# ── a number must be in the quote ──

@pytest.mark.parametrize(("value", "text"), [
    (1200, "1 200 мастерских"), (3.5e9, "рынок 3,5 млрд рублей"), (2.9e9, "от 2,9–3,4 млрд ₽"), (0.18, "около 18%"),
    (18, "18 %"), (1200, "1.200 atölye"), (1.2e6, "$1.2 million"), (10, "у десяти из пятнадцати"), (0.5, "половина клиентов"),
    (0, "запретов не найдено"),
])
def test_value_is_found_in_the_quote(value, text):
    assert quantities.supported(value, [text])


def test_fabricated_value_is_refused(ws):
    sid = source(ws)
    assert claim(ws, sid, "работает 1 200 мастерских", 1200) == "C0001"
    with pytest.raises(CliError) as exc:
        claim(ws, sid, "работает 1 200 мастерских", 9.9e9)
    assert exc.value.code == "VALUE_NOT_IN_QUOTE"


def test_number_from_the_agents_own_statement_is_no_provenance(run, good):
    sid = next(iter(ledger.sources(good)))
    quote = ledger.snapshot_text(good, ledger.sources(good)[sid]).splitlines()[0][:40]
    cid = claim(good, sid, quote, statement="Рынок — 777 млрд ₽")
    report = good.stage_dir("F1") / "report.md"
    report.write_text(report.read_text(encoding="utf-8").replace("## Пробелы", f"Рынок — 777 млрд ₽ [{cid}].\n\n## Пробелы", 1),
                      encoding="utf-8")
    _, out, _ = run("check", good.root, "--phase", "F1")
    assert "NUMBER_WITHOUT_PROVENANCE" in out and "777" in out


@pytest.mark.parametrize("text", ["2 000 ₽", "чек 2000 руб", "15 USD", "$15", "в 17 раз", "1 999 мастерских"])
def test_measured_numbers_are_not_mistaken_for_years_or_counts(text):
    assert parse_numbers(text)


# ── independent sources ──

@pytest.mark.parametrize(("url", "domain"), [
    ("https://shop.example.com./x", "example.com"), ("https://firma.com.ua", "firma.com.ua"), ("https://a.co.za", "a.co.za"),
    ("http://10.1.3.4/x", "10.1.3.4"), ("https://www.example.ru", "example.ru"),
])
def test_registrable_domain(url, domain):
    assert ledger.registrable_domain(url) == domain


def test_reprint_on_a_second_domain_is_one_source_even_when_not_cited(run, good):
    a, b = (source(good, f"https://{x}.example.{z}/reprint") for x, z in (("one", "com"), ("two", "net")))
    cid = ledger.add_claim(good, phase="F1", statement="Мастерских 1 200", kind="fact", level=2, value=1200, critical=True,
                           quotes=[{"source_id": s, "text": "работает 1 200 мастерских"} for s in (a, b)])
    _, out, _ = run("check", good.root, "--phase", "F1", "--only", "citations")
    assert any("SINGLE_SOURCE_CRITICAL" in line and cid in line and "ERROR" in line for line in out.splitlines())


def test_field_data_enters_only_through_ingest(run, ws, monkeypatch):
    stdin(monkeypatch, PAGE)
    code, _, err = run("source", "add", ws.root, "--url", "https://x.example/1", "--title", "t", "--publisher", "p",
                       "--type", "field_interview", "--tier", "primary", "--snapshot-stdin")
    assert code and "FIELD_SOURCE_VIA_INGEST" in err
    with pytest.raises(SystemExit):
        run("source", "add", ws.root, "--url", "u", "--title", "t", "--publisher", "p", "--type", "news", "--tier",
            "primary", "--snapshot-stdin", "--via", "human")


# ── calculators use what the ledger holds ──

def test_calc_input_must_equal_the_cited_claim(ws):
    cid = claim(ws, source(ws), "работает 1 200 мастерских", 1200)
    inputs = {"N": {"value": 1200, "claim": cid}, "p": 0.5, "f": 1, "price": 10}
    assert calc.register_output(str(ws.root), "F1", calc.run("bottom_up", inputs))["calc_id"] == "K0001"
    inputs["N"]["value"] = 9000
    with pytest.raises(CliError) as exc:
        calc.register_output(str(ws.root), "F1", calc.run("bottom_up", inputs))
    assert exc.value.code == "INPUT_DIFFERS_FROM_CLAIM"


def test_assumption_range_may_feed_scenarios(ws):
    cid = ledger.add_claim(ws, phase="F3", statement="Проблема есть у 55–70 % мастерских", kind="assumption", level=1, value=0.62)
    for share, ok in ((0.55, True), (0.7, True), (0.9, False)):
        out = calc.run("bottom_up", {"N": 100, "p": {"value": share, "claim": cid}, "f": 1, "price": 10})
        if ok:
            calc.register_output(str(ws.root), "F3", out)
        else:
            with pytest.raises(CliError):
                calc.register_output(str(ws.root), "F3", out)


@pytest.mark.parametrize(("measured", "code"), [
    ({"sam": 9e9}, "MEASURED_WITHOUT_REF"), ({"sam": {"value": 9e9, "ref": "C0001"}}, "INPUT_DIFFERS_FROM_CLAIM"),
    ({"sam": {"value": 1, "ref": "C0999"}}, "UNKNOWN_CLAIM"),
])
def test_checkpoint_measures_only_ledger_values(ws, measured, code):
    claim(ws, source(ws), "работает 1 200 мастерских", 1200)
    out = calc.run("gate_check", {"gate": "G1", "thresholds": [{"metric": "sam", "op": ">=", "value": 1}], "measured": measured})
    with pytest.raises(CliError) as exc:
        calc.register_output(str(ws.root), "F1", out)
    assert exc.value.code == code


def test_scorecard_refuses_fractions_and_nan_is_not_a_number():
    with pytest.raises(CliError):
        calc.run("bottom_up", {"N": float("nan"), "p": 1, "f": 1, "price": 1})
    from mros import registry

    ids = [c["id"] for c in registry.load().scorecard["criteria"]]
    with pytest.raises(CliError) as exc:
        calc.run("scorecard", {"scores": dict.fromkeys(ids, 4.9)})
    assert "whole number" in exc.value.message


def test_kano_tie_prefers_must_be():
    rows = [{"feature": "x", "functional": "like", "dysfunctional": "neutral"},
            {"feature": "x", "functional": "neutral", "dysfunctional": "dislike"}]
    from mros.calc.survey import KANO_ANSWERS

    rows = [{k: next((a for a in KANO_ANSWERS if v in a), v) if k != "feature" else v for k, v in r.items()} for r in rows]
    assert calc.run("kano", {"rows": rows})["result"]["features"][0]["category"] == "M"


def test_van_westendorp_warns_when_answers_do_not_overlap():
    rows = [{"too_cheap": 10 + i, "cheap": 20 + i, "expensive": 50 + i, "too_expensive": 60 + i} for i in range(5)]
    assert any(w.startswith("NO_OVERLAP") for w in calc.run("van_westendorp", {"rows": rows})["warnings"])


# ── digests and audits reach disk only when valid ──

def digest(**kw):
    return json.dumps({"question_id": "Q01", "agent": "desk-researcher", "status": "answered", "summary_ru": "Итог.",
                       "claim_ids": [], "source_ids": [], "gaps": [], "contradictions": [], "next_inputs": [],
                       "stats": {"searches": 1, "fetches": 1}, **kw}, ensure_ascii=False)


def test_digest_put(run, ws, monkeypatch):
    stdin(monkeypatch, digest())
    code, out, err = run("digest", "put", ws.root, "F1", "Q01")
    assert code == 0 and out.startswith("DIGEST stages/F1/findings/Q01.json · status=answered"), err
    stdin(monkeypatch, digest(claim_ids=["C0042"]))
    code, _, err = run("digest", "put", ws.root, "F1", "Q02")
    assert code and "UNKNOWN_REF" in err and not (ws.stage_dir("F1") / "findings" / "Q02.json").exists()
    stdin(monkeypatch, "{oops")
    assert "BAD_JSON" in run("digest", "put", ws.root, "F1", "Q02")[2]


def test_audit_put(run, ws, monkeypatch):
    cid = claim(ws, source(ws), "работает 1 200 мастерских", 1200)
    doc = {"phase": "F1", "auditor": "evidence-auditor", "mode": "standard", "audited_at": "2026-11-01",
           "claims": [{"claim_id": cid, "verdict": "supported", "reason": "цитата на месте", "checked": "snapshot"}],
           "summary": {"audited": 1, "critical_total": 0, "critical_audited": 0, "unsupported_critical": 0, "weak": 0}}
    stdin(monkeypatch, json.dumps(doc))
    code, out, err = run("audit", "put", ws.root, "F1")
    assert code == 0 and "audited=1" in out, err


# ── decisions ──

def test_no_decision_before_the_checkpoint_and_stop_is_final(run, ws):
    code, _, err = run("state", "decide", ws.root, "--unit", "F3", "--decision", "advance")
    assert code and "NOT_AT_CHECKPOINT" in err and state.unit(state.load(ws), "F3")["status"] == "PENDING"
    assert run("state", "decide", ws.root, "--unit", "F0", "--decision", "stop")[0] == 0
    assert "остановлено" in run("status", ws.root)[1] and "STOPPED at F0" in run("status", ws.root, "--plain")[1]
    state.set_status(ws, "F1", "IN_PROGRESS")
    assert "stopped" not in state.load(ws)


def test_parallel_updates_are_all_kept(ws):
    threads = [threading.Thread(target=state.event, args=(ws, f"событие {i}")) for i in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sum(e["text"].startswith("событие") for e in state.load(ws)["events"]) == 20


@pytest.mark.parametrize(("unit", "expected"), [("M-B5", "Этап 5 из 15"), ("D3", "Этап 3 из 8"), ("F1", "Этап 2 из 9")])
def test_explain_covers_every_track(run, unit, expected):
    code, out, _ = run("explain", unit)
    assert code == 0 and out.startswith(expected)


# ── the web is untrusted ──

@pytest.mark.parametrize("url", ["file:///etc/hosts", "http://127.0.0.1:8765/", "http://localhost/", "http://10.0.0.1/",
                                 "http://169.254.169.254/latest/meta-data", "ftp://example.org/x"])
def test_fetch_refuses_local_addresses(url, monkeypatch):
    monkeypatch.delenv("MROS_ALLOW_FILE_URLS", raising=False)
    with pytest.raises(CliError):
        fetch.check_public(url)


def test_evidence_ids_cannot_carry_markup():
    assert ref_link("C0012", "ref") == '<a class="ref" href="#c0012">C0012</a>'
    assert "<img" not in ref_link('x"><img src=x onerror=alert(1)>')


def test_csv_export_neutralises_formulas(ws):
    sid = source(ws, text="=HYPERLINK(1) это начало страницы, дальше обычный текст про мастерские и ремонт.")
    claim(ws, sid, "=HYPERLINK(1) это начало")
    rows = artifact.claims_csv(ledger.claims(ws), ledger.sources(ws)).splitlines()
    assert rows[0].startswith("id,stage") and ",'=HYPERLINK(1)" in rows[1]


@pytest.mark.parametrize("headers", [{"Host": "evil.example"}, {"Origin": "http://evil.example"}, {"X-MROS": "1"},
                                     {"Content-Length": "-1"}])
def test_page_server_refuses_foreign_requests(good, headers):
    artifact.write(good)
    httpd = serve.make_server(good, 0, log=lambda _m: None)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        conn = http.client.HTTPConnection(*httpd.server_address, timeout=5)
        conn.putrequest("POST", "/api/decision", skip_host="Host" in headers)
        sent = {"X-MROS": httpd.RequestHandlerClass.mros_token, "Content-Length": "2", **headers}
        for key, value in sent.items():
            conn.putheader(key, value)
        conn.endheaders(b"{}")
        assert conn.getresponse().status in (403, 413)
    finally:
        httpd.shutdown()
        httpd.server_close()


# ── what the first live run of the plugin tripped over ──

def test_project_is_the_working_folder_not_a_stranger_above(tmp_path, monkeypatch):
    from mros.paths import project_root

    monkeypatch.delenv("MROS_PROJECT", raising=False)
    (tmp_path / "research" / "other").mkdir(parents=True)
    (tmp_path / "research" / "other" / "state.json").write_text("{}")
    mine = tmp_path / "mine"
    mine.mkdir()
    monkeypatch.chdir(mine)
    assert project_root() == mine
    monkeypatch.chdir(tmp_path / "research" / "other")
    assert project_root() == tmp_path
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(mine)
    assert project_root() == tmp_path


def test_every_calculator_prints_an_example_that_runs(run):
    for name in calc.REGISTRY:
        code, out, err = run("calc", name, "--example")
        assert code == 0, err
        assert calc.run(name, json.loads(out))["result"], name


def test_doc_shows_methodology_and_nothing_else(run):
    assert "Research phase protocol" in run("doc", "methodology/PROTOCOL.md")[1]
    assert "methodology/PROTOCOL.md" in run("doc")[1]
    for path in ("../../README.md", "src/mros/cli.py", "/etc/hosts", "methodology/none.md"):
        assert run("doc", path)[0] == 2, path


def test_assumption_map_reads_the_workspace_hypotheses_file(run, ws):
    (ws.root / "hypotheses.yaml").write_text(
        "customer_problem:\n- {id: H01, statement_ru: Боль есть, importance: 5, evidence: 1}\neconomics: []\n", encoding="utf-8")
    code, out, err = run("calc", "assumption_map", "--in", ws.root / "hypotheses.yaml", "--ws", ws.root, "--phase", "F0")
    assert code == 0 and json.loads(out)["result"]["test_first"] == ["H01"], err
    (ws.root / "empty.yaml").write_text("customer_problem: []\n", encoding="utf-8")
    assert "no hypotheses" in run("calc", "assumption_map", "--in", ws.root / "empty.yaml")[2]


def test_digest_put_accepts_the_file_an_agent_wrote_in_place(run, ws):
    target = ws.stage_dir("F1") / "findings" / "Q03.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(digest(question_id="Q03"), encoding="utf-8")
    code, out, err = run("digest", "put", ws.root, "F1", "Q03", "--file", target)
    assert code == 0 and "findings/Q03.json" in out and json.loads(target.read_text(encoding="utf-8"))["question_id"] == "Q03", err
    assert "BAD_JSON" in run("digest", "put", ws.root, "F1", "Q04", "--file", ws.root / "none.json")[2]


def test_assumption_cannot_claim_high_confidence(ws):
    with pytest.raises(CliError) as exc:
        ledger.add_claim(ws, phase="F0", statement="Бюджет 1,5 млн ₽", kind="assumption", level=1, value=1.5e6, confidence="high")
    assert exc.value.code == "ASSUMPTION_CONFIDENCE"
