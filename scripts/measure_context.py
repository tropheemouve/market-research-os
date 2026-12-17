"""Measure the static context every agent spawn and the orchestrator carry (chars, words, estimated tokens).

Usage:  uv run python scripts/measure_context.py [--json] [--ws research/<slug>] [--unit F1]

Per agent: the agent file + every skill preloaded through its `skills:` frontmatter (SKILL.md only — references
load on demand) + a sample brief from `mros brief`. Orchestrator: CLAUDE.md + plugins/market-research-os/methodology/PROTOCOL.md +
plugins/market-research-os/commands/research-run.md. Token estimate: chars / 4 for Latin-heavy text, chars / 2.5 for Cyrillic-heavy.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "market-research-os"
sys.path.insert(0, str(PLUGIN / "src"))

from mros import brief  # noqa: E402
from mros.console import echo, echo_json  # noqa: E402
from mros.workspace import open_ws  # noqa: E402

WEB_AGENTS = {"desk-researcher", "voc-miner", "competitor-profiler"}


def est_tokens(text: str) -> int:
    if not text:
        return 0
    cyr = sum(1 for ch in text if "Ѐ" <= ch <= "ӿ")
    letters = sum(1 for ch in text if ch.isalpha()) or 1
    return round(len(text) / (2.5 if cyr / letters > 0.5 else 4))


def stats(text: str) -> dict:
    return {"chars": len(text), "words": len(text.split()), "tokens": est_tokens(text)}


def agent_parts(path: Path, ws, unit: str) -> dict:
    text = path.read_text(encoding="utf-8")
    meta = yaml.safe_load(text.split("---", 2)[1]) or {}
    skills = "".join((PLUGIN / "skills" / s / "SKILL.md").read_text(encoding="utf-8")
                     for s in meta.get("skills", []) or [])
    qid = "Q01" if path.stem in WEB_AGENTS else None
    sample = brief.build(ws, unit, qid, path.stem) if ws else ""
    static = text + skills
    return {"agent": path.stem, "agent_file": stats(text), "skills": stats(skills), "brief": stats(sample),
            "static": stats(static), "total": stats(static + sample)}


def measure(ws_path: str | None, unit: str) -> dict:
    ws = open_ws(ws_path) if ws_path else None
    agents = [agent_parts(p, ws, unit) for p in sorted((PLUGIN / "agents").glob("*.md"))]
    orch_files = [ROOT / "CLAUDE.md", PLUGIN / "methodology" / "PROTOCOL.md",
                  PLUGIN / "commands" / "research-run.md"]
    orch = "".join(p.read_text(encoding="utf-8") for p in orch_files)
    return {"agents": agents, "orchestrator": stats(orch),
            "orchestrator_files": [str(p.relative_to(ROOT)) for p in orch_files]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--ws", default="examples/demo-synthetic")
    ap.add_argument("--unit", default="F1")
    args = ap.parse_args()
    data = measure(args.ws, args.unit)
    if args.json:
        echo_json(data)
        return 0
    echo(f"{'agent':<22}{'file':>8}{'skills':>9}{'static':>9}{'brief':>8}{'total':>9}  chars (~tokens total)")
    for a in data["agents"]:
        echo(f"{a['agent']:<22}{a['agent_file']['chars']:>8}{a['skills']['chars']:>9}{a['static']['chars']:>9}"
             f"{a['brief']['chars']:>8}{a['total']['chars']:>9}  (~{a['total']['tokens']})")
    o = data["orchestrator"]
    echo(f"{'orchestrator':<22}{o['chars']:>8}{'':>9}{'':>9}{'':>8}{o['chars']:>9}  (~{o['tokens']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
