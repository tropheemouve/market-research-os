import json
import shutil
import subprocess
from pathlib import Path

from mros import runlog, schemas

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples" / "demo-synthetic"


def test_skill_cores_are_short_and_validator_enforces_it(tmp_path):
    for skill in (ROOT / "plugins" / "market-research-os" / "skills").glob("*/SKILL.md"):
        assert len(skill.read_text(encoding="utf-8").splitlines()) <= 60, skill.parent.name
    ok = subprocess.run(["bash", str(ROOT / "scripts" / "validate-skills.sh")], capture_output=True, text=True)
    assert ok.returncode == 0, ok.stdout
    skills = tmp_path / "skills"
    shutil.copytree(ROOT / "plugins" / "market-research-os" / "skills" / "market-sizing", skills / "market-sizing")
    core = skills / "market-sizing" / "SKILL.md"
    lines = core.read_text(encoding="utf-8").splitlines()
    core.write_text("\n".join(lines + ["filler"] * (61 - len(lines))) + "\n", encoding="utf-8")
    bad = subprocess.run(["bash", str(ROOT / "scripts" / "validate-skills.sh")], capture_output=True, text=True,
                         env={"SKILLS_DIR": str(skills), "PATH": "/usr/bin:/bin"})
    assert bad.returncode == 1 and "61 lines" in bad.stdout


def test_agent_files_are_short():
    for agent in (ROOT / "plugins" / "market-research-os" / "agents").glob("*.md"):
        assert len(agent.read_text(encoding="utf-8").splitlines()) <= 35, agent.stem


def test_protocol_rules_survive_the_trim():
    core = (ROOT / "plugins" / "market-research-os" / "skills" / "research-protocol" / "SKILL.md").read_text(encoding="utf-8").lower()
    for rule in ("fabricat", "untrusted", "snippet", "mros calc"):
        assert rule in core, rule
    assert "contact" in core or "outreach" in core


def test_digest_ls_and_compact_claims(run, ws):
    findings = ws / "stages" / "F1" / "findings"
    findings.mkdir(parents=True, exist_ok=True)
    for qid in ("Q01", "Q02"):
        (findings / f"{qid}.json").write_text(json.dumps({
            "question_id": qid, "agent": "desk-researcher", "status": "answered",
            "summary_ru": "Короткая сводка находки.", "claims": ["C0001"], "sources": ["S0001"]}), encoding="utf-8")
    code, out, _ = run("digest", "ls", ws, "F1")
    rows = out.strip().splitlines()
    assert code == 0 and len(rows) == 2
    assert all(" claims=" in r and " sources=" in r for r in rows)
    code, out, _ = run("claim", "list", DEMO, "--phase", "F1", "--compact")
    lines = out.strip().splitlines()
    assert code == 0 and lines and all(len(x) <= 80 for x in lines)
    assert lines[0].startswith("C") and "[" in lines[0] and " L" in lines[0]


def test_runlog_add_and_tokens(run, ws):
    code, out, err = run("runlog", "add", ws, "F1", "--agent", "desk-researcher", "--question", "Q01",
                         "--prompt-chars", "12000", "--reply-chars", "900", "--searches", "6", "--fetches", "5")
    assert code == 0, err
    data = json.loads((ws / "stages" / "F1" / "run-log.json").read_text(encoding="utf-8"))
    assert schemas.errors(data, "run-log") == [] and data["spawns"][0]["prompt_chars"] == 12000
    code, out, _ = run("tokens", ws, "--unit", "F1", "--json")
    row = json.loads(out)[0]
    assert row["prompt_tokens"] == 3000 and row["reply_tokens"] == 360 and row["budget"] == 300000
    assert row["status"] == "ok" and row["total"] == 3000 + 360 + row["orchestrator_tokens"]


def test_tokens_over_budget(run, ws):
    import yaml

    cfg = yaml.safe_load((ws / "config.yaml").read_text(encoding="utf-8"))
    cfg["budgets"]["tokens_per_unit"] = 1000
    (ws / "config.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")
    run("runlog", "add", ws, "F1", "--agent", "quant-modeler", "--prompt-chars", "20000", "--reply-chars", "0")
    code, out, _ = run("tokens", ws, "--unit", "F1")
    assert code == 0 and "over" in out


def test_legacy_v01_runlog_is_readable(run, ws):
    legacy = {"phase": "F1", "mode": "emulated", "subagent_calls": {"collect": 2, "phase-writer": 1},
              "questions": [{"id": "Q01", "agent": "desk-researcher", "status": "answered", "claims": 5, "sources": 3,
                             "searches": 4, "fetches": 6, "failed_fetches": 1},
                            {"id": "Q02", "agent": "voc-miner", "status": "partial", "claims": 2, "sources": 2,
                             "searches": 3, "fetches": 2, "failed_fetches": 0}],
              "totals": {"searches": 7, "fetches": 8, "failed_fetches": 1}}
    (ws / "stages" / "F1" / "run-log.json").write_text(json.dumps(legacy), encoding="utf-8")
    code, out, _ = run("tokens", ws, "--unit", "F1")
    assert code == 0 and "F1: spawns=" in out and "budget 300000" in out
    data = runlog.load(runlog.open_ws(ws), "F1")
    assert data["unit"] == "F1" and data["spawns"] and "converted_from" in data["notes"]
