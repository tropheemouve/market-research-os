"""Gate and audit checks: gate.md fields, outcome equals the gate_check calc, auditor covered critical claims."""

from __future__ import annotations

import json
import re

from . import Context, load_json

LOCK_NAME = "thresholds.lock.json"


def check_lock(ctx: Context) -> None:
    """Thresholds written at the framing stage must not move after it (stage-gate: criteria before data)."""
    first = ctx.ws.units()[0]
    path = ctx.ws.stage_dir(first) / LOCK_NAME
    if not path.exists():
        return
    lock = json.loads(path.read_text(encoding="utf-8"))
    gates = ctx.ws.config()["gates"]
    now = gates["thresholds"]
    logged = {c["gate"] for c in gates.get("threshold_changes", [])}
    loc = f"config.yaml (lock: stages/{first}/{LOCK_NAME})"
    for gate in sorted(set(lock["gates"]) | set(now)):
        if lock["gates"].get(gate, []) == now.get(gate, []):
            continue
        if gate in logged:
            ctx.warn("gate", "THRESHOLDS_CHANGED_AFTER_F0", loc,
                     f"{gate} thresholds differ from the lock; change logged in gates.threshold_changes")
        else:
            ctx.error("gate", "THRESHOLDS_CHANGED_AFTER_F0", loc,
                      f"{gate} thresholds differ from those locked after {first}; restore them or log the change "
                      f"with gate, date and reason in gates.threshold_changes")


def gate_fields(text: str, names: dict[str, str]) -> dict[str, str]:
    out = {}
    for key, label in names.items():
        m = re.search(rf"^\s*[-*]?\s*\**{re.escape(label)}\**\s*:\s*\**(.*?)\**\s*$", text, re.M)
        if m:
            out[key] = m.group(1).strip()
    return out


def check(ctx: Context) -> None:
    check_lock(ctx)
    spec = ctx.structure
    for unit in ctx.units:
        text = ctx.doc(unit, "gate.md")
        loc = f"stages/{unit}/gate.md"
        if text is None:
            if ctx.unit_status(unit) in ("GATE_PENDING", "DONE"):
                ctx.error("gate", "GATE_MISSING", loc, f"{unit} is {ctx.unit_status(unit)} but has no gate review")
            continue
        fields = gate_fields(text, spec["gate_fields"])
        for key, label in spec["gate_fields"].items():
            if key not in fields and key != "thresholds":
                ctx.error("gate", "GATE_FIELD_MISSING", loc, f"field «{label}:» is missing")
        if spec["gate_fields"]["thresholds"] not in text:
            ctx.error("gate", "GATE_FIELD_MISSING", loc, f"section «{spec['gate_fields']['thresholds']}» is missing")
        outcome = fields.get("outcome", "").split()[0] if fields.get("outcome") else ""
        decision = fields.get("decision", "").split()[0] if fields.get("decision") else ""
        if outcome and outcome not in spec["gate_outcomes"]:
            ctx.error("gate", "BAD_GATE_OUTCOME", loc, f"outcome «{outcome}» not in {spec['gate_outcomes']}")
        if decision and decision not in spec["gate_decisions"]:
            ctx.error("gate", "BAD_GATE_DECISION", loc, f"decision «{decision}» not in {spec['gate_decisions']}")
        level = fields.get("max_level", "")
        if level and not re.match(r"^[1-5]\b", level):
            ctx.error("gate", "BAD_EVIDENCE_LEVEL", loc, f"max evidence level «{level}» must be 1–5")
        calcs = ctx.unit_calcs(unit, "gate_check")
        if not calcs:
            ctx.error("gate", "GATE_CALC_MISSING", loc, f"no gate_check calculation registered for {unit}")
            continue
        computed = calcs[-1]["result"]["outcome"]
        tripped = calcs[-1]["result"].get("kill_criteria_tripped") or []
        if tripped and not re.search(r"^\s*Kill-критерии\s*:.*KC\d", text, re.M):
            ctx.error("gate", "KILL_CRITERIA_NOT_REPORTED", loc,
                      f"gate_check tripped {', '.join(k['id'] for k in tripped)} but gate.md has no «Kill-критерии:» line "
                      f"naming them")
        field_phase = ctx.autonomy(unit) in ("field", "hybrid")
        if outcome and outcome != computed and not (outcome == "preliminary" and field_phase
                                                    and computed in ("pass", "borderline")):
            ctx.error("gate", "GATE_OUTCOME_MISMATCH", loc,
                      f"gate.md says «{outcome}» but {calcs[-1]['calc_id']} gate_check computed «{computed}»")


def check_audit(ctx: Context) -> None:
    for unit in ctx.units:
        if ctx.unit_status(unit) not in ("GATE_PENDING", "DONE") and ctx.doc(unit, "gate.md") is None:
            continue
        path = ctx.ws.stage_dir(unit) / "audit.json"
        loc = f"stages/{unit}/audit.json"
        if not path.exists():
            ctx.error("audit", "AUDIT_MISSING", loc, f"{unit} reached its gate without an evidence audit")
            continue
        audit = load_json(path)
        if not isinstance(audit, dict) or "claims" not in audit:
            ctx.error("audit", "AUDIT_MALFORMED", loc, "audit.json is not a valid audit")
            continue
        verdicts = {c["claim_id"]: c for c in audit["claims"]}
        critical = [cid for cid, c in ctx.claims.items()
                    if c["status"] == "active" and c["decision_critical"] and c["phase"] == unit]
        missing = [cid for cid in critical if cid not in verdicts]
        if missing:
            ctx.error("audit", "AUDIT_INCOMPLETE", loc, f"critical claims not audited: {', '.join(missing[:10])}")
        bad = [cid for cid in critical if cid in verdicts and verdicts[cid]["verdict"] in ("unsupported", "contradicted")
               and not verdicts[cid].get("resolution")]
        if bad:
            ctx.error("audit", "AUDIT_UNSUPPORTED_CRITICAL", loc,
                      f"critical claims judged unsupported/contradicted without resolution: {', '.join(bad)}")
