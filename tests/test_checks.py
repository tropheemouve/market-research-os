import json
import shutil
import time
from pathlib import Path

import pytest

from mros import cli, schemas

GOOD = Path(__file__).parent / "fixtures" / "workspaces" / "good"


@pytest.fixture
def good(tmp_path):
    dst = tmp_path / "good"
    shutil.copytree(GOOD, dst)
    return dst


def check(ws, *extra):
    import contextlib
    import io

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli.main(["check", str(ws), *map(str, extra)])
    return code, buf.getvalue()


def _append_jsonl(path, rec):
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _claim(ws, cid):
    recs = [json.loads(line) for line in (ws / "evidence" / "claims.jsonl").read_text(encoding="utf-8").splitlines()]
    return [r for r in recs if r["id"] == cid][-1]


def _replace(path, old, new):
    text = path.read_text(encoding="utf-8")
    assert old in text, old
    path.write_text(text.replace(old, new), encoding="utf-8")


def m_fabricated_quote(ws):
    rec = _claim(ws, "C0001")
    rec["quotes"][0]["text"] = "зарегистрировано 45 тыс. велосипедов"
    _append_jsonl(ws / "evidence" / "claims.jsonl", rec)


def m_number_without_provenance(ws):
    with (ws / "stages" / "F1" / "report.md").open("a", encoding="utf-8") as fh:
        fh.write("\nК 2030 году рынок вырастет до 57,8 млрд ₽.\n")


def m_missing_section(ws):
    _replace(ws / "stages" / "F1" / "report.md", "## Пробелы и допущения\n", "")


def m_task_not_covered(ws):
    _replace(ws / "stages" / "F1" / "report.md", "| 7 | Старт рекрутинга для Ф2 | GAP | — |\n", "")


def m_single_source_critical(ws):
    rec = _claim(ws, "C0001")
    rec["source_ids"], rec["quotes"] = rec["source_ids"][:1], rec["quotes"][:1]
    _append_jsonl(ws / "evidence" / "claims.jsonl", rec)


def m_placeholder(ws):
    _replace(ws / "stages" / "F1" / "report.md", "## Доказательства\n", "## Доказательства\n\nTBD: дописать.\n")


def m_injection(ws):
    recs = [json.loads(x) for x in (ws / "evidence" / "sources.jsonl").read_text(encoding="utf-8").splitlines()]
    rec = [r for r in recs if r["id"] == "S0004"][-1]
    rec["injection_flags"] = ["override_en"]
    _append_jsonl(ws / "evidence" / "sources.jsonl", rec)


def m_gate_mismatch(ws):
    _replace(ws / "stages" / "F1" / "gate.md", "Исход: pass", "Исход: fail")


def m_proxy_only_field(ws):
    (ws / "stages" / "F2").mkdir(parents=True, exist_ok=True)  # empty dirs are not tracked by git
    (ws / "stages" / "F2" / "gate.md").write_text(
        (ws / "stages" / "F1" / "gate.md").read_text(encoding="utf-8"), encoding="utf-8")


def m_superseded_cited(ws):
    rec = _claim(ws, "C0004")
    rec.update(status="superseded", superseded_by=None, note="устарело")
    _append_jsonl(ws / "evidence" / "claims.jsonl", rec)


def m_audit_missing(ws):
    (ws / "stages" / "F1" / "audit.json").unlink()


def m_divergence(ws):
    _append_jsonl(ws / "evidence" / "calcs.jsonl", {
        "calc_id": "K0099", "name": "triangulate", "phase": "F1", "inputs": {}, "input_claims": [],
        "result": {"flag": "DIVERGENT", "ratio": 4.0}, "output_file": "stages/F1/data/x.json",
        "created_at": "2026-11-01T00:00:00"})


def m_snapshot_tampered(ws):
    snap = ws / "evidence" / "snapshots" / "S0001.md"
    snap.write_text(snap.read_text(encoding="utf-8") + " Дописано позже.", encoding="utf-8")


def m_unknown_ref(ws):
    _replace(ws / "stages" / "F1" / "report.md", "[C0001].\n", "[C0001, C0999].\n")


MUTATIONS = [
    (m_fabricated_quote, "F1", "QUOTE_NOT_IN_SNAPSHOT"),
    (m_number_without_provenance, "F1", "NUMBER_WITHOUT_PROVENANCE"),
    (m_missing_section, "F1", "MISSING_SECTION"),
    (m_task_not_covered, "F1", "TASK_NOT_COVERED"),
    (m_single_source_critical, "F1", "SINGLE_SOURCE_CRITICAL"),
    (m_placeholder, "F1", "PLACEHOLDER"),
    (m_injection, "F1", "INJECTION_FLAGGED_SOURCE"),
    (m_gate_mismatch, "F1", "GATE_OUTCOME_MISMATCH"),
    (m_proxy_only_field, "F2", "PROXY_ONLY_FIELD_GATE"),
    (m_superseded_cited, "F1", "SUPERSEDED_CLAIM_CITED"),
    (m_audit_missing, "F1", "AUDIT_MISSING"),
    (m_divergence, "F1", "DIVERGENCE_NOT_DISCUSSED"),
    (m_snapshot_tampered, "F1", "SNAPSHOT_TAMPERED"),
    (m_unknown_ref, "F1", "UNKNOWN_REF"),
]


def test_good_fixture_passes(good):
    code, out = check(good, "--phase", "F1")
    assert code == 0, out
    assert "errors=0" in out


@pytest.mark.parametrize("mutate,phase,code", MUTATIONS, ids=[m[2] for m in MUTATIONS])
def test_mutation_is_caught(good, mutate, phase, code):
    mutate(good)
    exit_code, out = check(good, "--phase", phase)
    assert exit_code == 1, out
    assert f"ERROR   {code}" in out, out


def test_json_output_validates(good):
    m_placeholder(good)
    code, out = check(good, "--phase", "F1", "--json")
    data = json.loads(out)
    assert code == 1 and data["errors"] >= 1
    assert schemas.errors(data, "check-result") == []


def test_strict_turns_slop_into_error(good):
    _replace(good / "stages" / "F1" / "report.md", "## Доказательства\n",
             "## Доказательства\n\nВажно отметить, что рынок интересный.\n")
    assert check(good, "--phase", "F1")[0] == 0
    code, out = check(good, "--phase", "F1", "--strict")
    assert code == 1 and "SLOP" in out


def test_allow_number_comment(good):
    m_number_without_provenance(good)
    with (good / "stages" / "F1" / "report.md").open("a", encoding="utf-8") as fh:
        fh.write("<!-- mros:allow-number 57,8 млрд -->\n")
    assert check(good, "--phase", "F1")[0] == 0


def test_check_records_result_only_when_locked(good):
    before = (good / "state.json").read_text(encoding="utf-8")
    check(good, "--phase", "F1")
    assert (good / "state.json").read_text(encoding="utf-8") == before
    cli.main(["state", "lock", str(good), "--phase", "F1"])
    check(good, "--phase", "F1")
    st = json.loads((good / "state.json").read_text(encoding="utf-8"))
    assert st["last_check"]["errors"] == 0 and st["last_check"]["phase"] == "F1"


def test_check_is_fast(good):
    t0 = time.perf_counter()
    check(good, "--phase", "F1")
    assert time.perf_counter() - t0 < 10


def test_builder_regenerates_a_passing_fixture(tmp_path):
    import importlib.util

    spec = importlib.util.spec_from_file_location("build_good_ws", Path(__file__).parent / "fixtures" / "build_good_ws.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    root = mod.build(tmp_path / "rebuilt")
    assert check(root, "--phase", "F1")[0] == 0


def test_coverage_table_numbers_are_not_market_numbers(good):
    _replace(good / "stages" / "F1" / "report.md", "| 7 | Старт рекрутинга для Ф2 | GAP | — |",
             "| 7 | Старт рекрутинга: 100 ответов на сегмент | GAP | — |")
    assert check(good, "--phase", "F1")[0] == 0


def test_link_classification():
    from mros.checks.links import classify

    assert classify(200) == "ok" and classify(404) == "dead" and classify(410) == "dead"
    assert classify(403) == "blocked" and classify(507) == "blocked" and classify(None) == "unreachable"
