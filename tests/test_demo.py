import importlib.util
import json
import re
from pathlib import Path

import pytest

from mros import cli

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    import os

    os.environ["MROS_TODAY"] = "2026-11-01"
    spec = importlib.util.spec_from_file_location("build_demo", ROOT / "scripts" / "build_demo.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.build(tmp_path_factory.mktemp("demo") / "demo-synthetic")


def check(ws, *extra, capsys=None):
    code = cli.main(["check", str(ws), *map(str, extra)])
    return code


def test_demo_passes_all_checks(demo, capsys):
    assert check(demo) == 0, capsys.readouterr().out


def test_every_report_and_source_is_labelled_synthetic(demo):
    reports = list(demo.glob("stages/*/report.md")) + [demo / "final" / "executive-summary.md"]
    assert len(reports) == 10
    for r in reports:
        assert "SYNTHETIC" in r.read_text(encoding="utf-8"), r
    for line in (demo / "evidence" / "sources.jsonl").read_text(encoding="utf-8").splitlines():
        src = json.loads(line)
        assert "SYNTHETIC" in src["title"] or src["source_type"].startswith("field_"), src["id"]
        assert src["retrieved_via"] == "synthetic"


def test_rendered_html_exists(demo):
    assert len(list(demo.glob("stages/F*/report.html"))) == 9
    assert (demo / "final" / "executive-summary.html").exists()


def test_summary_scorecard_matches_calc(demo):
    calcs = [json.loads(x) for x in (demo / "evidence" / "calcs.jsonl").read_text(encoding="utf-8").splitlines()]
    total = [c for c in calcs if c["name"] == "scorecard"][-1]["result"]["total"]
    summary = (demo / "final" / "executive-summary.md").read_text(encoding="utf-8")
    assert re.search(rf"{int(total)} баллов из 100", summary)


def test_pivot_is_in_state_history(demo):
    st = json.loads((demo / "state.json").read_text(encoding="utf-8"))
    hist = " | ".join(next(u for u in st["units"] if u["id"] == "F2")["history"])
    assert "сегмент 1: fail" in hist and "pivot" in hist and "сегмент 2 прошёл" in hist


def test_proxy_only_field_evidence_fails_the_gate(demo, tmp_path, capsys):
    import shutil

    ws = tmp_path / "proxy"
    shutil.copytree(demo, ws)
    path = ws / "evidence" / "sources.jsonl"
    recs = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
    with path.open("a", encoding="utf-8") as fh:
        for r in recs:
            if r["source_type"] == "field_interview":
                fh.write(json.dumps(dict(r, retrieved_via="webfetch", source_type="voice_of_customer"),
                                    ensure_ascii=False) + "\n")
    capsys.readouterr()
    assert check(ws, "--phase", "F2") == 1
    assert "PROXY_ONLY_FIELD_GATE" in capsys.readouterr().out
