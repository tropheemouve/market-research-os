"""Citations check: refs resolve, quotes still verify, critical numbers have ≥2 independent domains."""

from __future__ import annotations

import hashlib

from .. import ledger, quantities
from . import Context, refs_in

DOCS = ("report.md", "gate.md")


def cited_ids(ctx: Context, unit: str) -> set[str]:
    ids: set[str] = set()
    for name in DOCS:
        text = ctx.doc(unit, name)
        if text:
            ids.update(refs_in(text))
    return ids


def _check_claim(ctx: Context, cid: str, loc: str) -> None:
    claim = ctx.claims[cid]
    if claim["status"] != "active":
        ctx.error("citations", "SUPERSEDED_CLAIM_CITED", loc, f"{cid} is superseded by {claim['superseded_by']}")
        return
    if claim["kind"] in ("fact", "estimate") and (not claim["source_ids"] or not claim["quotes"]):
        ctx.error("citations", "UNSOURCED_CLAIM", loc, f"{cid} ({claim['kind']}) has no source/quote")
    for q in claim["quotes"]:
        src = ctx.sources.get(q["source_id"])
        if src is None:
            ctx.error("citations", "UNKNOWN_REF", loc, f"{cid} quotes unknown source {q['source_id']}")
            continue
        path = ctx.ws.snapshot_path(src)
        if not path.exists():
            ctx.error("citations", "SNAPSHOT_MISSING", loc, f"{src['id']} snapshot file missing")
            continue
        text = path.read_text(encoding="utf-8")
        if hashlib.sha256(text.encode("utf-8")).hexdigest() != src["snapshot_sha256"]:
            ctx.error("citations", "SNAPSHOT_TAMPERED", loc, f"{src['id']} snapshot changed after it was recorded")
        if ledger.normalize(q["text"]) not in ledger.normalize(text):
            ctx.error("citations", "QUOTE_NOT_IN_SNAPSHOT", loc, f"{cid}: quote not in {src['id']}: «{q['text'][:60]}»")
    if claim["kind"] in ("fact", "estimate") and claim["value"] is not None \
            and not quantities.supported(claim["value"], [q["text"] for q in claim["quotes"]]):
        ctx.error("citations", "VALUE_NOT_IN_QUOTE", loc,
                  f"{cid}: value {claim['value']:g} does not appear in its quotes")
    field_only = claim["source_ids"] and all(
        ctx.sources.get(s, {}).get("source_type", "").startswith("field_") for s in claim["source_ids"])
    # the two-domain rule is the desk-research triangulation rule; direct field evidence is exempt
    if claim["decision_critical"] and claim["value"] is not None and claim["kind"] in ("fact", "estimate") \
            and not field_only:
        # the same text on two sites is one source reprinted twice, not two independent ones
        by_text = {ctx.sources[s]["snapshot_sha256"]: ctx.sources[s]["domain"] for s in claim["source_ids"] if s in ctx.sources}
        domains = set(by_text.values())
        if len(domains) < 2:
            note = (claim.get("note") or "").lower()
            if claim["confidence"] == "low" and "single-source" in note:
                ctx.warn("citations", "SINGLE_SOURCE_CRITICAL", loc, f"{cid}: one domain, flagged low-confidence")
            else:
                ctx.error("citations", "SINGLE_SOURCE_CRITICAL", loc,
                          f"{cid}: decision-critical number from {len(domains)} domain(s) {sorted(domains)}; "
                          "triangulate or mark confidence=low with a 'single-source' note")


def check(ctx: Context) -> None:
    for unit in ctx.units:
        cited = cited_ids(ctx, unit)
        loc = f"stages/{unit}/report.md"
        # a critical claim moves the gate whether or not the report cites it
        critical = {cid for cid, c in ctx.claims.items()
                    if c["status"] == "active" and c["decision_critical"] and c["phase"] == unit}
        for cid in sorted(critical - cited):
            _check_claim(ctx, cid, f"evidence/claims.jsonl:{cid}")
        for rid in sorted(cited):
            if rid.startswith("C"):
                if rid not in ctx.claims:
                    ctx.error("citations", "UNKNOWN_REF", loc, f"[{rid}] does not resolve to a claim")
                else:
                    _check_claim(ctx, rid, loc)
            elif rid.startswith("S") and rid not in ctx.sources:
                ctx.error("citations", "UNKNOWN_REF", loc, f"[{rid}] does not resolve to a source")
            elif rid.startswith("K") and rid not in ctx.calcs:
                ctx.error("citations", "UNKNOWN_REF", loc, f"[{rid}] does not resolve to a calculation")
        used = {s for c in ctx.claims.values() if c["status"] == "active" for s in c["source_ids"]}
        used |= {r for r in cited if r.startswith("S")}
        for sid, src in ctx.sources.items():
            if unit in src["phases"] and sid not in used:
                ctx.warn("citations", "ORPHAN_SOURCE", f"evidence/sources.jsonl:{sid}",
                         f"{sid} was stored for {unit} but no claim uses it", strict_error=True)
