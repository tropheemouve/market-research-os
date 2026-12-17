"""Token accounting: `mros runlog add` records each agent spawn, `mros tokens` sums them against the unit budget.

Estimates use chars / 4 for Latin-heavy text and chars / 2.5 for Cyrillic-heavy text; prompts and replies of the
agents are counted, the orchestrator's own static context is added once per unit.
"""

from __future__ import annotations

import json
import re

import yaml

from . import schemas
from .clock import now_iso
from .console import CliError, echo, echo_json
from .paths import plugin_root
from .workspace import Workspace, open_ws

DEFAULT_TOKENS_PER_UNIT = 300_000
LATIN, CYRILLIC = 4.0, 2.5
ORCHESTRATOR_FILES = ("methodology/PROTOCOL.md", "commands/research-run.md")


def est_tokens(chars: int, cyrillic: bool = False) -> int:
    return round(chars / (CYRILLIC if cyrillic else LATIN))


def text_tokens(text: str) -> int:
    letters = sum(1 for ch in text if ch.isalpha()) or 1
    cyr = sum(1 for ch in text if "Ѐ" <= ch <= "ӿ")
    return est_tokens(len(text), cyr / letters > 0.5)


def _legacy(old: dict) -> dict:
    """v0.1 run-logs listed questions and subagent call counts; keep the numbers, chars stay unknown (null)."""
    spawns = [{"at": None, "agent": q.get("agent", "unknown"), "question": q.get("id"), "prompt_chars": None,
               "reply_chars": None, "searches": q.get("searches"), "fetches": q.get("fetches"),
               "failed_fetches": q.get("failed_fetches"), "status": q.get("status")} for q in old.get("questions", [])]
    collected = sum(1 for q in old.get("questions", []))
    for name, count in (old.get("subagent_calls") or {}).items():
        if name == "collect":
            continue
        agent = re.sub(r"\s*\(.*\)$", "", name)
        spawns += [{"at": None, "agent": agent, "question": None, "prompt_chars": None, "reply_chars": None,
                    "searches": None, "fetches": None, "failed_fetches": None, "status": None}] * int(count)
    notes = {k: v for k, v in old.items() if k not in ("phase", "questions", "subagent_calls")}
    notes["converted_from"] = f"v0.1 run-log ({collected} questions); prompt and reply sizes were not recorded"
    return {"unit": old.get("phase", "?"), "spawns": spawns, "notes": notes}


def load(ws: Workspace, unit: str) -> dict:
    path = ws.stage_dir(unit) / "run-log.json"
    if not path.exists():
        return {"unit": unit, "spawns": [], "notes": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    if "spawns" not in data:
        data = _legacy(data)
    schemas.validate(data, "run-log")
    return data


def save(ws: Workspace, unit: str, data: dict) -> None:
    schemas.validate(data, "run-log")
    path = ws.stage_dir(unit) / "run-log.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def add(ws: Workspace, unit: str, agent: str, prompt_chars: int, reply_chars: int, question: str | None = None,
        searches: int | None = None, fetches: int | None = None, failed: int | None = None,
        status: str | None = None) -> dict:
    if unit not in ws.units():
        raise CliError("UNKNOWN_UNIT", f"'{unit}' is not a unit of this workspace")
    data = load(ws, unit)
    data["spawns"].append({"at": now_iso(), "agent": agent, "question": question, "prompt_chars": prompt_chars,
                           "reply_chars": reply_chars, "searches": searches, "fetches": fetches,
                           "failed_fetches": failed, "status": status})
    save(ws, unit, data)
    return data


def orchestrator_tokens() -> int:
    root = plugin_root()
    return sum(text_tokens((root / f).read_text(encoding="utf-8")) for f in ORCHESTRATOR_FILES if (root / f).exists())


def agent_static_tokens(agent: str) -> int:
    """Agent file + preloaded SKILL.md files — what every spawn of this agent carries before the brief."""
    root = plugin_root()
    path = root / "agents" / f"{agent}.md"
    if not path.exists():
        return 0
    text = path.read_text(encoding="utf-8")
    meta = yaml.safe_load(text.split("---", 2)[1]) or {}
    for skill in meta.get("skills", []) or []:
        sk = root / "skills" / skill / "SKILL.md"
        text += sk.read_text(encoding="utf-8") if sk.exists() else ""
    return text_tokens(text)


BRIEF_TOKENS = 800  # a compact brief is ≤3000 chars


def unit_tokens(ws: Workspace, unit: str) -> dict:
    data = load(ws, unit)
    recorded = [s for s in data["spawns"] if s["prompt_chars"] is not None]
    estimated = [s for s in data["spawns"] if s["prompt_chars"] is None]
    prompt = sum(est_tokens(s["prompt_chars"]) for s in recorded)
    reply = sum(est_tokens(s["reply_chars"] or 0, cyrillic=True) for s in recorded)
    est = sum(agent_static_tokens(s["agent"]) + BRIEF_TOKENS for s in estimated)
    orch = orchestrator_tokens() if data["spawns"] else 0
    total = prompt + reply + est + orch
    budget = int(ws.config()["budgets"].get("tokens_per_unit", DEFAULT_TOKENS_PER_UNIT))
    return {"unit": unit, "spawns": len(data["spawns"]), "recorded": len(recorded), "estimated": len(estimated),
            "prompt_tokens": prompt, "reply_tokens": reply, "estimated_tokens": est, "orchestrator_tokens": orch,
            "total": total, "budget": budget, "status": "ok" if total <= budget else "over"}


def cmd_add(args) -> int:
    data = add(open_ws(args.ws), args.unit, args.agent, args.prompt_chars, args.reply_chars, args.question,
               args.searches, args.fetches, args.failed, args.status)
    echo(f"RUNLOG {args.unit} spawns={len(data['spawns'])}")
    return 0


def cmd_tokens(args) -> int:
    ws = open_ws(args.ws)
    units = [args.unit] if args.unit else [u for u in ws.units() if (ws.stage_dir(u) / "run-log.json").exists()]
    rows = [unit_tokens(ws, u) for u in units]
    if args.json:
        echo_json(rows)
        return 0
    echo("estimate: chars/4 Latin, chars/2.5 Cyrillic; spawns without recorded sizes use agent file + preloaded "
         f"skills + a {BRIEF_TOKENS}-token brief")
    for r in rows:
        echo(f"{r['unit']}: spawns={r['spawns']} (recorded {r['recorded']}, estimated {r['estimated']}) · "
             f"prompts ~{r['prompt_tokens']} · replies ~{r['reply_tokens']} · estimated ~{r['estimated_tokens']} · "
             f"orchestrator ~{r['orchestrator_tokens']} · total ~{r['total']} / budget {r['budget']} · {r['status']}")
    if not rows:
        echo("no run-log yet")
    return 0


def register(sub) -> None:
    p = sub.add_parser("runlog", help="record agent spawns for token accounting")
    rs = p.add_subparsers(dest="runlog_cmd", required=True)
    a = rs.add_parser("add")
    a.add_argument("ws")
    a.add_argument("unit")
    a.add_argument("--agent", required=True)
    a.add_argument("--question")
    a.add_argument("--prompt-chars", type=int, required=True)
    a.add_argument("--reply-chars", type=int, required=True)
    a.add_argument("--searches", type=int)
    a.add_argument("--fetches", type=int)
    a.add_argument("--failed", type=int)
    a.add_argument("--status")
    a.set_defaults(func=cmd_add)
    t = sub.add_parser("tokens", help="estimated tokens per unit from run-logs vs budgets.tokens_per_unit")
    t.add_argument("ws")
    t.add_argument("--unit")
    t.add_argument("--json", action="store_true")
    t.set_defaults(func=cmd_tokens)
