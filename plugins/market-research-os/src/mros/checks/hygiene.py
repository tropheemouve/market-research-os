"""Hygiene: placeholders, AI-slop phrases, and citing injection-flagged sources."""

from __future__ import annotations

import re
from functools import lru_cache

import yaml

from ..paths import registry_dir
from . import Context, refs_in, strip_code

PLACEHOLDER_RE = re.compile(r"\bTBD\b|\bTODO\b|\bFIXME\b|\bXXX\b|\[citation needed\]|\{\{|\blorem\b|\?\?\?", re.I)
CHARTER_PLACEHOLDERS = ("[продукт]", "[сегмент]", "[гео]", "[дата]", "[название]", "[клиенты]", "[задачу]")


@lru_cache(maxsize=1)
def slop_patterns() -> list[re.Pattern]:
    data = yaml.safe_load((registry_dir() / "slop-blocklist.yaml").read_text(encoding="utf-8"))
    return [re.compile(p, re.I) for p in data["ru"] + data["en"]]


def _lines(text: str):
    return enumerate(strip_code(text).splitlines(), 1)


def check(ctx: Context) -> None:
    for unit in ctx.units:
        for name in ("report.md", "gate.md"):
            text = ctx.doc(unit, name)
            if not text:
                continue
            loc = f"stages/{unit}/{name}"
            for lineno, line in _lines(text):
                m = PLACEHOLDER_RE.search(line)
                if m:
                    ctx.error("hygiene", "PLACEHOLDER", f"{loc}:{lineno}", f"placeholder «{m.group(0)}»")
                for rx in slop_patterns():
                    s = rx.search(line)
                    if s:
                        ctx.warn("hygiene", "SLOP", f"{loc}:{lineno}", f"filler phrase «{s.group(0)}»",
                                 strict_error=True)
            cited_sources = set()
            for rid in refs_in(text):
                if rid.startswith("S"):
                    cited_sources.add(rid)
                elif rid.startswith("C") and rid in ctx.claims:
                    cited_sources.update(ctx.claims[rid]["source_ids"])
            for sid in sorted(cited_sources):
                src = ctx.sources.get(sid)
                if src and src["injection_flags"] and not src.get("reviewed"):
                    ctx.error("hygiene", "INJECTION_FLAGGED_SOURCE", loc,
                              f"{sid} has injection flags {src['injection_flags']} and is not reviewed")
    if "F0" in ctx.units and ctx.unit_status("F0") in ("GATE_PENDING", "DONE"):
        charter = (ctx.ws.root / "charter.md").read_text(encoding="utf-8")
        for ph in CHARTER_PLACEHOLDERS:
            if ph in charter:
                ctx.error("hygiene", "PLACEHOLDER", "charter.md", f"charter still contains template field {ph}")
