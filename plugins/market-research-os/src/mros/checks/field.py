"""Field honesty: a field phase cannot pass its gate on desk proxies alone; a stage modelled on assumptions never
passes; a final decision that rests on assumed or skipped stages says so."""

from __future__ import annotations

from . import Context
from .gate import gate_fields


def check(ctx: Context) -> None:
    labels = {"outcome": ctx.structure["gate_fields"]["outcome"]}
    check_assumed(ctx, labels)
    for unit in ctx.units:
        if ctx.autonomy(unit) != "field":
            continue
        text = ctx.doc(unit, "gate.md")
        if not text:
            continue
        outcome = (gate_fields(text, labels).get("outcome") or "").split()
        if not outcome or outcome[0] != "pass":
            continue
        field_vias = {"human", "synthetic"} if ctx.config.get("synthetic") else {"human"}
        human = [c for c in ctx.claims.values()
                 if c["status"] == "active" and c["phase"] == unit and c["evidence_level"] >= 2
                 and any(ctx.sources.get(s, {}).get("retrieved_via") in field_vias for s in c["source_ids"])]
        if not human:
            ctx.error("field", "PROXY_ONLY_FIELD_GATE", f"stages/{unit}/gate.md",
                      f"{unit} is a field phase: outcome «pass» needs ingested field data (retrieved_via=human); "
                      "proxy evidence caps it at «preliminary»")


def check_assumed(ctx: Context, labels: dict) -> None:
    replaced = [u for u in ctx.units if ctx.unit_basis(u) in ("assumptions", "skipped")]
    for unit in replaced:
        if ctx.unit_basis(unit) != "assumptions":
            continue
        text = ctx.doc(unit, "gate.md") or ""
        outcome = (gate_fields(text, labels).get("outcome") or "").split()
        if outcome and outcome[0] == "pass":
            ctx.error("field", "ASSUMED_STAGE_PASS", f"stages/{unit}/gate.md",
                      f"{unit} is modelled on assumptions: its checkpoint can be «preliminary» at best, never «pass»")
        report = ctx.doc(unit, "report.md") or ""
        if report and "допущени" not in report.split("## Ответы", 1)[0].lower():
            ctx.error("field", "ASSUMED_STAGE_UNLABELLED", f"stages/{unit}/report.md",
                      f"{unit} is modelled on assumptions but its «Вывод» does not say so")
        level_up = [c["id"] for c in ctx.claims.values()
                    if c["status"] == "active" and c["phase"] == unit and c["evidence_level"] > 1
                    and c["kind"] not in ("derived",)]
        if level_up:
            ctx.error("field", "ASSUMED_STAGE_EVIDENCE_LEVEL", f"stages/{unit}/report.md",
                      f"{unit} is modelled on assumptions; claims above evidence level 1: {', '.join(level_up[:5])}")
    final = ctx.units[-1] if ctx.units else None
    if replaced and final and final not in replaced:
        from .. import registry

        report = ctx.doc(final, "report.md") or ""
        verdict = report.split("## Ответы", 1)[0].lower()
        silent = [u for u in replaced if u.lower() not in verdict and registry.public_name(u).lower() not in verdict]
        if report and silent:
            ctx.error("field", "DECISION_ON_ASSUMPTIONS_UNDISCLOSED", f"stages/{final}/report.md",
                      f"stages {', '.join(silent)} were modelled on assumptions or skipped; the final «Вывод» must "
                      "name each of them")
