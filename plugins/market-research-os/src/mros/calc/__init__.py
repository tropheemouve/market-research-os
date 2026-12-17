"""Deterministic calculators. Agents never do arithmetic: they call `mros calc <name>`.

Input values may be plain numbers or {"value": 123, "claim": "C0012"}; claim refs are preserved in the output
and, with --ws, registered in evidence/calcs.jsonl so derived numbers keep their provenance.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from .. import jsonl, ledger, quantities, schemas
from ..clock import now_iso
from ..console import CliError, echo, echo_json
from ..paths import plugin_root
from ..workspace import open_ws


@dataclass(frozen=True)
class Calc:
    name: str
    description: str
    func: Callable[[dict], tuple[Any, str, list[str]]]  # inputs → (result, formula, warnings)


REGISTRY: dict[str, Calc] = {}


def calculator(name: str, description: str):
    def deco(func):
        REGISTRY[name] = Calc(name, description, func)
        return func
    return deco


def resolve(obj: Any, refs: list[str]) -> Any:
    """Replace {"value": x, "claim": "C…"} leaves with x, collecting claim ids."""
    if isinstance(obj, dict):
        if "value" in obj and "claim" in obj and set(obj) <= {"value", "claim", "note"}:
            refs.append(obj["claim"])
            return obj["value"]
        return {k: resolve(v, refs) for k, v in obj.items()}
    if isinstance(obj, list):
        return [resolve(v, refs) for v in obj]
    return obj


def num(inputs: dict, key: str, *, lo: float | None = None, hi: float | None = None, default: Any = ...) -> float:
    if key not in inputs or inputs[key] is None:
        if default is not ...:
            return default
        raise CliError("MISSING_INPUT", f"input '{key}' is required")
    try:
        value = float(inputs[key])
    except (TypeError, ValueError) as exc:
        raise CliError("BAD_INPUT", f"input '{key}' must be a number, got {inputs[key]!r}") from exc
    if not math.isfinite(value):
        raise CliError("BAD_INPUT", f"input '{key}' must be a finite number, got {inputs[key]!r}")
    if lo is not None and value < lo:
        raise CliError("BAD_INPUT", f"input '{key}'={value} is below {lo}")
    if hi is not None and value > hi:
        raise CliError("BAD_INPUT", f"input '{key}'={value} is above {hi}")
    return value


def share(inputs: dict, key: str, default: Any = ...) -> float:
    return num(inputs, key, lo=0.0, hi=1.0, default=default)


def rows_from(inputs: dict) -> list[dict]:
    if "rows" in inputs:
        rows = inputs["rows"]
    elif "csv" in inputs:
        path = Path(inputs["csv"])
        if not path.is_absolute() and inputs.get("_base_dir"):
            path = Path(inputs["_base_dir"]) / path
        if not path.exists():
            raise CliError("MISSING_INPUT", f"csv file not found: {path}")
        with path.open(encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
    else:
        raise CliError("MISSING_INPUT", "provide 'rows' (inline) or 'csv' (path)")
    if not rows:
        raise CliError("EMPTY_DATA", "no data rows")
    return rows


def rnd(value: Any, digits: int = 6) -> Any:
    if isinstance(value, float):
        return round(value, digits)
    if isinstance(value, dict):
        return {k: rnd(v, digits) for k, v in value.items()}
    if isinstance(value, list):
        return [rnd(v, digits) for v in value]
    return value


def run(name: str, raw_inputs: dict, base_dir: Path | None = None) -> dict:
    if name not in REGISTRY:
        raise CliError("UNKNOWN_CALC_NAME", f"no calculator '{name}' (see mros calc --list)")
    refs: list[str] = []
    plain = resolve(raw_inputs, refs)
    if base_dir is not None:
        plain["_base_dir"] = str(base_dir)
    try:
        result, formula, warnings = REGISTRY[name].func(plain)
    except (ValueError, ZeroDivisionError, KeyError, TypeError, IndexError, OverflowError) as exc:
        raise CliError("CALC_ERROR", f"{name}: {exc}") from exc
    digest = hashlib.sha256(json.dumps([name, raw_inputs], sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return {
        "calc_id": f"X{digest[:8]}", "name": name, "inputs": raw_inputs,
        "input_claims": list(dict.fromkeys(refs)), "formula": formula, "result": rnd(result),
        "warnings": warnings,
    }


def _same(a: float, b: float) -> bool:
    """Equal up to rounding, or the same share written once as 0.3 and once as 30."""
    return any(abs(a - x) <= max(abs(x) * 0.005, 1e-9) for x in (b, b / 100, b * 100))


def _claim_holds(claim: dict, value: float) -> bool:
    """The claim's value, or, for an assumption stated as a range («55–70 %»), a bound named in its statement."""
    if claim["value"] is not None and _same(value, claim["value"]):
        return True
    return claim["kind"] == "assumption" and quantities.supported(value, [claim["statement_ru"]])


def cited_values(obj: Any) -> list[tuple[str, float]]:
    """Every (claim id, value) pair inside calculator inputs."""
    if isinstance(obj, dict):
        if "value" in obj and "claim" in obj:
            number = isinstance(obj["value"], int | float) and not isinstance(obj["value"], bool)
            return [(obj["claim"], float(obj["value"]))] if number else []  # answers such as «yes» carry no figure
        return [pair for v in obj.values() for pair in cited_values(v)]
    if isinstance(obj, list):
        return [pair for v in obj for pair in cited_values(v)]
    return []


def _numbers_in(obj: Any) -> list[float]:
    if isinstance(obj, bool):
        return []
    if isinstance(obj, int | float):
        return [float(obj)]
    if isinstance(obj, dict | list):
        return [n for v in (obj.values() if isinstance(obj, dict) else obj) for n in _numbers_in(v)]
    return []


def _verify_measured(inputs: dict, claims: dict, calcs: dict) -> None:
    """A checkpoint may only compare numbers that exist in the ledger: each measured value names its claim or calc."""
    for metric, m in (inputs.get("measured") or {}).items():
        ref = m.get("ref") if isinstance(m, dict) else None
        if not ref:
            raise CliError("MEASURED_WITHOUT_REF", f"measured.{metric} needs {{\"value\": …, \"ref\": \"C0012\"}} or a K#### ref", exit_code=4)
        rec = claims.get(ref) or calcs.get(ref)
        if rec is None:
            raise CliError("UNKNOWN_CLAIM", f"measured.{metric}: {ref} is not in the ledger", exit_code=4)
        have = _numbers_in(rec["result"]) if "result" in rec else [rec["value"]] if rec["value"] is not None else []
        if not any(_same(float(m["value"]), v) for v in have):
            raise CliError("INPUT_DIFFERS_FROM_CLAIM", f"measured.{metric}={m['value']} but {ref} holds {have[:5]}", exit_code=4)


def register_output(ws_path: str, phase: str, out: dict) -> dict:
    ws = open_ws(ws_path)
    with jsonl.locked(ws.evidence):
        return _register(ws, phase, out)


def _register(ws, phase: str, out: dict) -> dict:
    claims = ledger.claims(ws)
    for cid in out["input_claims"]:
        if cid not in claims:
            raise CliError("UNKNOWN_CLAIM", f"{cid} referenced by the calc inputs is not in the ledger", exit_code=4)
        if claims[cid]["status"] != "active":
            raise CliError("UNKNOWN_CLAIM", f"{cid} is superseded; cite the active claim", exit_code=4)
    for cid, value in cited_values(out["inputs"]):
        have = claims[cid]["value"]
        if not _claim_holds(claims[cid], value):
            raise CliError("INPUT_DIFFERS_FROM_CLAIM", f"the input cites {cid} with value {value:g}, but the claim holds "
                           f"{have if have is not None else 'no value'}", exit_code=4)
    existing = jsonl.fold(ws.calcs_path, "calc_id")
    if out["name"] == "gate_check":
        _verify_measured(out["inputs"], claims, existing)
    calc_id = jsonl.next_id(existing, "K")
    out = dict(out, calc_id=calc_id)
    data_dir = ws.stage_dir(phase) / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    out_file = data_dir / f"calc-{out['name']}-{calc_id[1:]}.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    record = {"calc_id": calc_id, "name": out["name"], "phase": phase, "inputs": out["inputs"],
              "input_claims": out["input_claims"], "result": out["result"],
              "output_file": str(out_file.relative_to(ws.root)), "created_at": now_iso()}
    schemas.validate(record, "calc-record")
    jsonl.append(ws.calcs_path, record)
    return out


def cmd_calc(args) -> int:
    if args.list or not args.name:
        for name in sorted(REGISTRY):
            echo(f"{name:<18} {REGISTRY[name].description}")
        return 0
    if args.example:
        if args.name not in REGISTRY:
            raise CliError("UNKNOWN_CALC_NAME", f"no calculator '{args.name}' (see mros calc --list)")
        echo((plugin_root() / "methodology" / "calc-examples" / f"{args.name}.json").read_text(encoding="utf-8").rstrip())
        return 0
    if not args.input:
        raise CliError("MISSING_INPUT", "use --in input.json (or .yaml); --example prints a sample")
    in_path = Path(args.input)
    try:
        text = in_path.read_text(encoding="utf-8")
        raw = yaml.safe_load(text) if in_path.suffix in (".yaml", ".yml") else json.loads(text)
        if not isinstance(raw, dict):
            raise ValueError("the input must be one object")
    except (OSError, ValueError, yaml.YAMLError) as exc:
        raise CliError("BAD_INPUT_FILE", f"{in_path}: {exc}") from exc
    if args.name == "gate_check" and args.ws and "kill_criteria" not in raw:
        structured = [k for k in open_ws(args.ws).config().get("kill_criteria", []) if isinstance(k, dict)]
        if structured:
            raw = dict(raw, kill_criteria=structured)
    out = run(args.name, raw, base_dir=in_path.parent.resolve())
    if args.ws:
        if not args.phase:
            raise CliError("MISSING_PHASE", "--ws requires --phase")
        out = register_output(args.ws, args.phase, out)
    if args.out:
        Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    echo_json(out)
    return 0


def register(sub) -> None:
    p = sub.add_parser("calc", help="deterministic calculators with provenance")
    p.add_argument("name", nargs="?")
    p.add_argument("--list", action="store_true")
    p.add_argument("--example", action="store_true", help="print a sample input for this calculator")
    p.add_argument("--in", dest="input")
    p.add_argument("--out")
    p.add_argument("--ws")
    p.add_argument("--phase")
    p.set_defaults(func=cmd_calc)


# Import calculator modules so they register themselves.
from . import decision, economics, pricing, sizing, survey  # noqa: E402,F401
