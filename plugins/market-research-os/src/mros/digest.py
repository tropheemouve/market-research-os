"""Digests and audits: agents write them through `put` (validated, atomic), the orchestrator reads `ls` lines.

Most agents have no Write tool, so `mros digest put` and `mros audit put` are the only way their result reaches disk.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from . import jsonl, ledger, schemas, state
from .console import CliError, echo
from .workspace import open_ws


def lines(ws, unit: str) -> list[str]:
    out = []
    for path in sorted((ws.stage_dir(unit) / "findings").glob("*.json")):
        try:
            d = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            out.append(f"{path.stem} INVALID_JSON")
            continue
        summary = " ".join(str(d.get("summary_ru", "")).split())
        summary = summary if len(summary) <= 100 else summary[:99] + "…"
        out.append(f"{d.get('question_id', path.stem)} {d.get('status', '?')} claims={len(d.get('claim_ids', []))} "
                   f"sources={len(d.get('source_ids', []))} gaps={len(d.get('gaps', []))} · {summary}")
    return out


def cmd_ls(args) -> int:
    rows = lines(open_ws(args.ws), args.unit)
    for row in rows or ["no digests"]:
        echo(row)
    return 0


def _read_json(args) -> dict:
    """From --file, or stdin. Agents use --file: a heredoc with braces needs the user's permission every time."""
    where = args.file or "stdin"
    try:
        data = json.loads(Path(args.file).read_text(encoding="utf-8") if args.file else sys.stdin.read())
    except (OSError, json.JSONDecodeError) as exc:
        raise CliError("BAD_JSON", f"{where} is not valid JSON: {exc}", exit_code=2) from exc
    if not isinstance(data, dict):
        raise CliError("BAD_JSON", f"{where} must hold one JSON object", exit_code=2)
    return data


def _require_known(ids: list[str], known: dict, what: str) -> None:
    missing = [i for i in ids if i not in known]
    if missing:
        raise CliError("UNKNOWN_REF", f"{what} not in the ledger: {', '.join(missing[:5])}", exit_code=3)


def cmd_put(args) -> int:
    ws = open_ws(args.ws)
    state.unit(state.load(ws), args.unit)
    if not re.fullmatch(r"Q\d{2,}", args.question):
        raise CliError("BAD_QUESTION_ID", "question id must look like Q01", exit_code=2)
    data = dict(_read_json(args), question_id=args.question)
    schemas.validate(data, "digest")
    _require_known(data["claim_ids"], ledger.claims(ws), "claims")
    _require_known(data["source_ids"], ledger.sources(ws), "sources")
    path = ws.stage_dir(args.unit) / "findings" / f"{args.question}.json"
    jsonl.write_atomic(path, json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    echo(f"DIGEST {path.relative_to(ws.root)} · status={data['status']} · claims={len(data['claim_ids'])} · "
         f"sources={len(data['source_ids'])} · gaps={len(data['gaps'])}")
    return 0


def cmd_audit_put(args) -> int:
    ws = open_ws(args.ws)
    state.unit(state.load(ws), args.unit)
    data = dict(_read_json(args), phase=args.unit)
    schemas.validate(data, "audit")
    _require_known([c["claim_id"] for c in data["claims"]], ledger.claims(ws), "claims")
    path = ws.stage_dir(args.unit) / "audit.json"
    jsonl.write_atomic(path, json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    s = data["summary"]
    echo(f"AUDIT {path.relative_to(ws.root)} · audited={s['audited']} · critical={s['critical_total']} · "
         f"unsupported critical={s['unsupported_critical']} · weak={s['weak']}")
    return 0


def register(sub) -> None:
    a = sub.add_parser("audit", help="store an evidence audit")
    as_ = a.add_subparsers(dest="audit_cmd", required=True)
    s = as_.add_parser("put", help="validate audit JSON and write stages/<unit>/audit.json")
    s.add_argument("ws")
    s.add_argument("unit")
    s.add_argument("--file", help="JSON file to take (it may already be the target file); default: stdin")
    s.set_defaults(func=cmd_audit_put)
    p = sub.add_parser("digest", help="store and list agent digests")
    ds = p.add_subparsers(dest="digest_cmd", required=True)
    s = ds.add_parser("ls")
    s.add_argument("ws")
    s.add_argument("unit")
    s.set_defaults(func=cmd_ls)
    s = ds.add_parser("put", help="validate digest JSON and write stages/<unit>/findings/<question>.json")
    s.add_argument("ws")
    s.add_argument("unit")
    s.add_argument("question", help="Q01, Q02, …")
    s.add_argument("--file", help="JSON file to take (it may already be the target file); default: stdin")
    s.set_defaults(func=cmd_put)
