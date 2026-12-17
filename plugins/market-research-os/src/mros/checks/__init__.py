"""`mros check`: deterministic self-verification of a research workspace.

Deterministic checks run before any LLM review: they are cheaper and harder to fool. Every check returns
findings (severity, code, location, message); any error makes the command exit 1.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from functools import cached_property
from pathlib import Path

import yaml

from .. import ledger, registry, schemas
from .. import state as state_mod
from ..console import CliError, echo, echo_json
from ..paths import registry_dir
from ..workspace import Workspace, open_ws

REF_RE = re.compile(r"\[((?:[CSK]\d{4,}(?:\s*[,;]\s*)?)+)\]")
ID_RE = re.compile(r"[CSK]\d{4,}")
GATED = ("GATE_PENDING", "DONE")


@dataclass
class Finding:
    check: str
    severity: str
    code: str
    location: str
    message: str


@dataclass
class Context:
    ws: Workspace
    units: list[str]
    strict: bool = False
    online: bool = False
    findings: list[Finding] = field(default_factory=list)

    def error(self, check: str, code: str, location: str, message: str) -> None:
        self.findings.append(Finding(check, "error", code, location, message))

    def warn(self, check: str, code: str, location: str, message: str, strict_error: bool = False) -> None:
        sev = "error" if (strict_error and self.strict) else "warning"
        self.findings.append(Finding(check, sev, code, location, message))

    @cached_property
    def reg(self) -> registry.Registry:
        return registry.load()

    @cached_property
    def config(self) -> dict:
        return self.ws.config()

    @cached_property
    def state(self) -> dict:
        return state_mod.load(self.ws)

    @cached_property
    def sources(self) -> dict[str, dict]:
        return ledger.sources(self.ws)

    @cached_property
    def claims(self) -> dict[str, dict]:
        return ledger.claims(self.ws)

    @cached_property
    def calcs(self) -> dict[str, dict]:
        return ledger.calcs(self.ws)

    @cached_property
    def structure(self) -> dict:
        return yaml.safe_load((registry_dir() / "report-structure.yaml").read_text(encoding="utf-8"))

    def unit_status(self, unit: str) -> str:
        for u in self.state["units"]:
            if u["id"] == unit:
                return u["status"]
        return "PENDING"

    def unit_basis(self, unit: str) -> str:
        """evidence (default), assumptions or skipped — see state.BASES."""
        for u in self.state["units"]:
            if u["id"] == unit:
                return u.get("basis") or ("skipped" if u["status"] == "SKIPPED" else "evidence")
        return "evidence"

    def gated(self, unit: str) -> bool:
        return self.unit_status(unit) in GATED or (self.ws.stage_dir(unit) / "gate.md").exists()

    def doc(self, unit: str, name: str) -> str | None:
        path = self.ws.stage_dir(unit) / name
        return path.read_text(encoding="utf-8") if path.exists() else None

    def tasks(self, unit: str) -> list[str]:
        if unit.startswith("F"):
            return self.reg.phase(unit)["tasks"]
        return [registry.task_text(t) for t in self.reg.stage(unit)["tasks"]]

    def autonomy(self, unit: str) -> str:
        return self.reg.phase(unit)["autonomy"] if unit.startswith("F") else self.reg.stage(unit)["autonomy"]

    def unit_calcs(self, unit: str, name: str | None = None) -> list[dict]:
        return [c for c in self.calcs.values() if c["phase"] == unit and (name is None or c["name"] == name)]


def refs_in(text: str) -> list[str]:
    out: list[str] = []
    for m in REF_RE.finditer(text):
        out += ID_RE.findall(m.group(1))
    return out


def strip_code(text: str) -> str:
    """Remove fenced blocks, inline code and HTML comments (keeps line count for locations)."""
    text = re.sub(r"```.*?```", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    text = re.sub(r"<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    return re.sub(r"`[^`\n]*`", "", text)


def run_checks(ws: Workspace, phase: str | None = None, only: list[str] | None = None, strict: bool = False,
               online: bool = False) -> Context:
    from . import citations, gate, hygiene, links, numbers, pii, schema, structure
    from .field import check as field_check

    units_all = ws.units()
    if phase and phase not in units_all:
        raise CliError("UNKNOWN_UNIT", f"'{phase}' is not a unit of this workspace ({', '.join(units_all)})")
    ctx = Context(ws=ws, units=[phase] if phase else units_all, strict=strict, online=online)
    checks = {"schema": schema.check, "citations": citations.check, "numbers": numbers.check,
              "structure": lambda ctx: (structure.check(ctx), structure.check_summary(ctx)), "gate": gate.check, "hygiene": hygiene.check,
              "audit": gate.check_audit, "field": field_check, "pii": pii.check, "links": links.check}
    selected = only or [k for k in checks if k != "links" or online]
    for name in selected:
        if name not in checks:
            raise CliError("UNKNOWN_CHECK", f"unknown check '{name}' (known: {', '.join(checks)})")
        try:
            checks[name](ctx)
        except CliError as exc:
            ctx.error(name, exc.code, str(ws.root), exc.message)
    return ctx


def summarize(ctx: Context) -> tuple[int, int]:
    errors = sum(1 for f in ctx.findings if f.severity == "error")
    return errors, len(ctx.findings) - errors


def cmd_check(args) -> int:
    ws = open_ws(args.ws)
    only = [x.strip() for x in args.only.split(",")] if args.only else None
    ctx = run_checks(ws, args.phase, only, args.strict, args.online)
    errors, warnings = summarize(ctx)
    if args.json:
        echo_json({"workspace": str(ws.root), "phase": args.phase, "strict": args.strict, "errors": errors,
                   "warnings": warnings, "findings": [asdict(f) for f in ctx.findings]})
    else:
        for f in sorted(ctx.findings, key=lambda f: (f.check, f.severity != "error", f.code, f.location)):
            echo(f"{f.severity.upper():<7} {f.code:<28} {f.location}  {f.message}")
        echo(f"CHECK {ws.root.name} phase={args.phase or 'all'}: errors={errors} warnings={warnings}")
    try:
        if state_mod.load(ws).get("lock"):  # only session-driven phases need it (read by the Stop hook)
            state_mod.record_check(ws, args.phase, errors, warnings)
    except CliError:
        pass
    return 1 if errors else 0


def register(sub) -> None:
    p = sub.add_parser("check", help="deterministic self-verification of a workspace")
    p.add_argument("ws")
    p.add_argument("--phase", help="unit to check (F1, M-B5); default: all")
    p.add_argument("--only", help="comma-separated checks: schema,citations,numbers,structure,gate,hygiene,audit,field,pii,links")
    p.add_argument("--strict", action="store_true", help="slop and orphan warnings become errors")
    p.add_argument("--json", action="store_true")
    p.add_argument("--online", action="store_true", help="also check that source URLs still resolve")
    p.set_defaults(func=cmd_check)


def load_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


__all__ = ["Context", "Finding", "run_checks", "refs_in", "strip_code", "load_json", "schemas"]
