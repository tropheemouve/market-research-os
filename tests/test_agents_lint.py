import json
import re
from pathlib import Path

import pytest
import yaml

from mros import cli

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "market-research-os"
AGENTS = sorted((PLUGIN / "agents").glob("*.md"))
COMMANDS = sorted((PLUGIN / "commands").glob("*.md"))
SECTIONS = ["## Role", "## Inputs", "## Process", "## Output contract", "## Budget", "## DO NOT", "## Close with"]
WEB_SEARCH = {"desk-researcher", "voc-miner", "competitor-profiler"}
WEB_FETCH = WEB_SEARCH | {"evidence-auditor"}


def fm(path):
    return yaml.safe_load(path.read_text(encoding="utf-8").split("---", 2)[1])


def tools(path):
    t = fm(path)["tools"]
    return {x.strip() for x in (t.split(",") if isinstance(t, str) else t)}


def test_eight_agents_and_nine_commands():
    assert len(AGENTS) == 8 and len(COMMANDS) == 9


@pytest.mark.parametrize("path", AGENTS, ids=[p.stem for p in AGENTS])
def test_agent_frontmatter_and_sections(path):
    meta = fm(path)
    for key in ("name", "description", "tools", "model"):
        assert meta.get(key), key
    assert meta["name"] == path.stem
    assert meta["model"] in ("sonnet", "opus", "haiku", "inherit")
    text = path.read_text(encoding="utf-8")
    positions = [text.find(s) for s in SECTIONS]
    assert all(p >= 0 for p in positions), [s for s, p in zip(SECTIONS, positions, strict=True) if p < 0]
    assert positions == sorted(positions)
    assert "Agent" not in tools(path), "leaf workers must not spawn subagents"


def test_web_tools_only_where_allowed():
    for path in AGENTS:
        t = tools(path)
        assert ("WebSearch" in t) == (path.stem in WEB_SEARCH), path.stem
        assert ("WebFetch" in t) == (path.stem in WEB_FETCH), path.stem


@pytest.mark.parametrize("path", COMMANDS, ids=[p.stem for p in COMMANDS])
def test_command_frontmatter(path):
    assert fm(path).get("description")


def test_research_run_points_to_protocol():
    assert "methodology/PROTOCOL.md" in (PLUGIN / "commands" / "research-run.md").read_text(encoding="utf-8")


def test_every_mentioned_mros_subcommand_exists():
    parser = cli.build_parser()
    known = set(next(a for a in parser._actions if a.dest == "command").choices)
    files = AGENTS + COMMANDS + [PLUGIN / "methodology" / "PROTOCOL.md", ROOT / "CLAUDE.md"]
    for path in files:
        for sub in re.findall(r"\bmros\s+([a-z][a-z-]*)", path.read_text(encoding="utf-8")):
            assert sub in known, f"{path.name}: mros {sub}"


def test_line_caps():
    count = lambda p: len(p.read_text(encoding="utf-8").splitlines())  # noqa: E731
    assert count(ROOT / "CLAUDE.md") <= 150
    assert count(PLUGIN / "methodology" / "PROTOCOL.md") <= 250
    assert all(count(p) <= 120 for p in AGENTS)
    assert all(count(p) <= 120 for p in COMMANDS)


def test_plugin_manifest_and_hooks():
    import tomllib

    import mros

    manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    assert manifest["name"] == "market-research-os"
    versions = {tomllib.loads(p.read_text(encoding="utf-8"))["project"]["version"]
                for p in (ROOT / "pyproject.toml", PLUGIN / "pyproject.toml")}
    assert versions == {manifest["version"]} == {mros.__version__}
    deps = [sorted(tomllib.loads(p.read_text(encoding="utf-8"))["project"]["dependencies"])
            for p in (ROOT / "pyproject.toml", PLUGIN / "pyproject.toml")]
    assert deps[0] == deps[1]
    assert not (ROOT / ".claude" / "settings.json").exists()
    hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    stop = hooks["Stop"][0]["hooks"][0]["command"]
    assert "${CLAUDE_PLUGIN_ROOT}" in stop and "stop_guard.py" in stop
    post = hooks["PostToolUse"][0]
    assert post["matcher"] == "WebFetch"
    assert "${CLAUDE_PLUGIN_ROOT}" in post["hooks"][0]["command"] and "webfetch_scan.py" in post["hooks"][0]["command"]
    for script in ("stop_guard.py", "webfetch_scan.py"):
        assert (PLUGIN / "hooks" / script).is_file()
