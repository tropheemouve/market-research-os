"""Schema check: config, state, every ledger line, digests, calc outputs, chart data, audits."""

from __future__ import annotations

from .. import jsonl, schemas
from ..console import CliError
from . import Context, load_json


def _validate(ctx: Context, obj, name: str, location: str) -> None:
    for problem in schemas.errors(obj, name)[:3]:
        ctx.error("schema", "SCHEMA_INVALID", location, f"{name}: {problem}")


def check(ctx: Context) -> None:
    ws = ctx.ws
    _validate(ctx, ctx.config, "config", "config.yaml")
    _validate(ctx, ctx.state, "state", "state.json")
    for path, name in ((ws.sources_path, "source"), (ws.claims_path, "claim"), (ws.calcs_path, "calc-record")):
        try:
            for lineno, rec in jsonl.iter_records(path):
                _validate(ctx, rec, name, f"{path.relative_to(ws.root)}:{lineno}")
        except CliError as exc:
            ctx.error("schema", exc.code, str(path.relative_to(ws.root)), exc.message)
    for unit in ctx.units:
        pdir = ws.stage_dir(unit)
        for path in sorted((pdir / "findings").glob("*.json")):
            obj = load_json(path)
            loc = str(path.relative_to(ws.root))
            if obj is None:
                ctx.error("schema", "MALFORMED_JSON", loc, "not valid JSON")
                continue
            _validate(ctx, obj, "digest", loc)
        for path in sorted((pdir / "data").glob("*.json")):
            obj = load_json(path)
            loc = str(path.relative_to(ws.root))
            if obj is None:
                ctx.error("schema", "MALFORMED_JSON", loc, "not valid JSON")
                continue
            if path.name.startswith("calc-"):
                _validate(ctx, obj, "calc", loc)
            elif isinstance(obj, dict) and "type" in obj:
                try:
                    schemas.load_schema(f"charts/{obj['type']}")
                except FileNotFoundError:
                    ctx.error("schema", "UNKNOWN_CHART_TYPE", loc, f"no chart schema for type '{obj['type']}'")
                    continue
                _validate(ctx, obj, f"charts/{obj['type']}", loc)
        audit = pdir / "audit.json"
        if audit.exists():
            obj = load_json(audit)
            if obj is None:
                ctx.error("schema", "MALFORMED_JSON", str(audit.relative_to(ws.root)), "not valid JSON")
            else:
                _validate(ctx, obj, "audit", str(audit.relative_to(ws.root)))
