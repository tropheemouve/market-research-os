"""Evidence ledger: sources (with stored snapshots) and claims (with quotes verified against snapshots)."""

from __future__ import annotations

import hashlib
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from . import injection, jsonl, quantities, schemas
from .clock import now_iso
from .console import CliError, echo, echo_json
from .workspace import Workspace, open_ws

SNAPSHOT_LIMIT = 20_000
TRACKING_PARAMS = re.compile(r"^(utm_.*|fbclid|gclid|yclid|_openstat|mc_cid|mc_eid|ysclid|from_block)$", re.I)
SECOND_LEVEL = {
    "co.uk", "org.uk", "ac.uk", "gov.uk", "com.au", "com.br", "com.tr", "gov.tr", "org.tr", "com.cn",
    "gov.ru", "org.ru", "com.ru", "net.ru", "msk.ru", "spb.ru", "edu.ru", "co.jp", "com.mx", "gob.mx", "co.in",
}
GENERIC_SECOND_LEVEL = {"com", "co", "net", "org", "gov", "gob", "gouv", "edu", "ac", "or", "ne", "go", "gen", "biz", "info"}
VIAS = ["websearch", "webfetch", "curl", "human", "kb", "synthetic"]
WEB_VIAS = ["webfetch", "curl", "websearch"]  # field data enters through `mros ingest`, knowledge-base facts through `kb import`
KINDS = ["fact", "estimate", "assumption", "derived"]


# ───────────── URL helpers ─────────────

def canonical_url(url: str) -> str:
    parts = urlsplit(url.strip())
    scheme = (parts.scheme or "https").lower()
    host = (parts.hostname or "").lower().rstrip(".")
    if host.startswith("www."):
        host = host[4:]
    port = f":{parts.port}" if parts.port and parts.port not in (80, 443) else ""
    path = parts.path or "/"
    if len(path) > 1 and path.endswith("/"):
        path = path.rstrip("/")
    query = urlencode(sorted((k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
                             if not TRACKING_PARAMS.match(k)))
    return urlunsplit((scheme, host + port, path, query, ""))


def registrable_domain(url: str) -> str:
    host = (urlsplit(url).hostname or "").lower().rstrip(".").removeprefix("www.")
    labels = host.split(".")
    if labels[-1].isdigit() or ":" in host:
        return host  # an IP address is its own domain
    # «shop.co.za», «firma.com.ua»: a generic second level under a country code is part of the public suffix
    generic = len(labels[-1]) == 2 and len(labels) >= 3 and labels[-2] in GENERIC_SECOND_LEVEL
    if len(labels) >= 3 and (generic or ".".join(labels[-2:]) in SECOND_LEVEL):
        return ".".join(labels[-3:])
    if len(labels) >= 2:
        return ".".join(labels[-2:])
    return host or urlsplit(url).scheme or "local"


# ───────────── text normalization for quote matching ─────────────

_QUOTES = str.maketrans({"«": '"', "»": '"', "„": '"', "“": '"', "”": '"', "’": "'", "‘": "'",
                         "–": "-", "—": "-", "−": "-", "ё": "е", "Ё": "Е", " ": " ", " ": " "})


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(_QUOTES).casefold()
    return re.sub(r"\s+", " ", text).strip()


# ───────────── loading ─────────────

def sources(ws: Workspace) -> dict[str, dict]:
    return jsonl.fold(ws.sources_path, "id")


def claims(ws: Workspace) -> dict[str, dict]:
    return jsonl.fold(ws.claims_path, "id")


def calcs(ws: Workspace) -> dict[str, dict]:
    return jsonl.fold(ws.calcs_path, "calc_id")


def snapshot_text(ws: Workspace, source: dict) -> str:
    path = ws.snapshot_path(source)
    if not path.exists():
        raise CliError("SNAPSHOT_MISSING", f"{source['id']}: snapshot file {source['snapshot']} not found")
    return path.read_text(encoding="utf-8")


def quote_in_snapshot(ws: Workspace, source: dict, quote: str) -> bool:
    return normalize(quote) in normalize(snapshot_text(ws, source))


# ───────────── writing ─────────────

def add_source(ws: Workspace, **kw) -> tuple[str, bool]:
    with jsonl.locked(ws.evidence):
        return _add_source(ws, **kw)


def _add_source(ws: Workspace, *, url: str, title: str, publisher: str, source_type: str, tier: str, snapshot: str,
               published: str | None = None, phase: str | None = None, via: str = "webfetch",
               method: str | None = None, market_note: str | None = None) -> tuple[str, bool]:
    """Add a source; returns (id, created). Duplicate canonical URLs return the existing id."""
    if not snapshot or not snapshot.strip():
        raise CliError("EMPTY_SNAPSHOT", "a source needs snapshot text from an actual fetch (snippets are leads, not sources)")
    if via not in VIAS:
        raise CliError("BAD_VIA", f"--via must be one of {', '.join(VIAS)}")
    existing = sources(ws)
    canon = canonical_url(url)
    for rec in existing.values():
        if rec["canonical_url"] == canon:
            if phase and phase not in rec["phases"]:
                rec = dict(rec, phases=rec["phases"] + [phase])
                schemas.validate(rec, "source")
                jsonl.append(ws.sources_path, rec)
            return rec["id"], False

    sid = jsonl.next_id(existing, "S")
    snapshot = snapshot.replace("\r\n", "\n").replace("\r", "\n")  # stable hash across platforms and readers
    truncated = len(snapshot) > SNAPSHOT_LIMIT
    text = snapshot[:SNAPSHOT_LIMIT] + (f"\n[…truncated {len(snapshot) - SNAPSHOT_LIMIT} chars]" if truncated else "")
    ws.snapshots.mkdir(parents=True, exist_ok=True)
    (ws.snapshots / f"{sid}.md").write_text(text, encoding="utf-8")
    rec = {
        "id": sid, "url": url.strip(), "canonical_url": canon, "domain": registrable_domain(canon),
        "publisher": publisher, "title": title, "published_date": published, "retrieved_at": now_iso(),
        "source_type": source_type, "tier": tier, "method": method, "market_definition_note": market_note,
        "snapshot": f"evidence/snapshots/{sid}.md", "snapshot_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "snapshot_truncated": truncated, "injection_flags": injection.scan(text), "reviewed": False,
        "phases": [phase] if phase else [], "retrieved_via": via,
    }
    schemas.validate(rec, "source")
    jsonl.append(ws.sources_path, rec)
    return sid, True


def parse_quote(raw: str) -> dict:
    if "::" not in raw:
        raise CliError("BAD_QUOTE", "quote must look like 'S0001::verbatim text'")
    sid, text = raw.split("::", 1)
    return {"source_id": sid.strip(), "text": text.strip()}


def add_claim(ws: Workspace, **kw) -> str:
    with jsonl.locked(ws.evidence):
        return _add_claim(ws, **kw)


def _add_claim(ws: Workspace, *, phase: str, statement: str, kind: str, level: int, stage: str | None = None,
              source_ids: list[str] | None = None, quotes: list[dict] | None = None, value: float | None = None,
              unit: str | None = None, year: int | None = None, currency: str | None = None, geo: str | None = None,
              critical: bool = False, confidence: str = "medium", derived_from: str | None = None,
              input_claims: list[str] | None = None, contradicts: list[str] | None = None,
              note: str | None = None) -> str:
    if kind not in KINDS:
        raise CliError("BAD_KIND", f"kind must be one of {', '.join(KINDS)}")
    if kind == "assumption" and confidence == "high":
        raise CliError("ASSUMPTION_CONFIDENCE", "an assumption has no evidence yet: use --confidence low (or medium)", exit_code=3)
    source_ids = list(dict.fromkeys(source_ids or []))
    quotes = quotes or []
    known_sources = sources(ws)
    for q in quotes:
        if q["source_id"] not in source_ids:
            source_ids.append(q["source_id"])
    for sid in source_ids:
        if sid not in known_sources:
            raise CliError("UNKNOWN_SOURCE", f"{sid} is not in the ledger", exit_code=3)
    if kind in ("fact", "estimate"):
        if not source_ids or not quotes:
            raise CliError("UNSOURCED_FACT", f"kind={kind} needs at least one source and one verbatim quote", exit_code=3)
    for q in quotes:
        if len(q["text"]) < 8:
            raise CliError("QUOTE_TOO_SHORT", "quotes must be at least 8 characters", exit_code=3)
        if not quote_in_snapshot(ws, known_sources[q["source_id"]], q["text"]):
            raise CliError("QUOTE_NOT_IN_SNAPSHOT", f"quote not found in {q['source_id']} snapshot: «{q['text'][:80]}»",
                           exit_code=3)
    if kind in ("fact", "estimate") and value is not None and not quantities.supported(value, [q["text"] for q in quotes]):
        raise CliError("VALUE_NOT_IN_QUOTE", f"value {value:g} does not appear in the quote; quote the passage that holds "
                       "the number, drop --value, or compute it with mros calc and add a derived claim", exit_code=3)
    derived = None
    if kind == "derived" or derived_from:
        if not derived_from:
            raise CliError("DERIVED_WITHOUT_CALC", "kind=derived needs --derived-from <calc_id>", exit_code=3)
        if derived_from not in calcs(ws):
            raise CliError("UNKNOWN_CALC", f"{derived_from} is not in evidence/calcs.jsonl", exit_code=3)
        derived = {"calc_id": derived_from, "input_claims": list(input_claims or calcs(ws)[derived_from]["input_claims"])}
    existing = claims(ws)
    for cid in contradicts or []:
        if cid not in existing:
            raise CliError("UNKNOWN_CLAIM", f"{cid} is not in the ledger", exit_code=4)
    cid = jsonl.next_id(existing, "C")
    rec = {
        "id": cid, "phase": phase, "stage": stage, "statement_ru": statement.strip(), "value": value, "unit": unit,
        "year": year, "currency": currency, "geo": geo, "kind": kind, "evidence_level": int(level),
        "source_ids": source_ids, "quotes": quotes, "decision_critical": bool(critical), "confidence": confidence,
        "derived_from": derived, "contradicts": list(contradicts or []), "status": "active", "superseded_by": None,
        "note": note, "created_at": now_iso(),
    }
    schemas.validate(rec, "claim")
    jsonl.append(ws.claims_path, rec)
    return cid


def supersede(ws: Workspace, claim_id: str, by: str | None, reason: str) -> None:
    with jsonl.locked(ws.evidence):
        _supersede(ws, claim_id, by, reason)


def _supersede(ws: Workspace, claim_id: str, by: str | None, reason: str) -> None:
    existing = claims(ws)
    if claim_id not in existing:
        raise CliError("UNKNOWN_CLAIM", f"{claim_id} is not in the ledger", exit_code=4)
    if by and by not in existing:
        raise CliError("UNKNOWN_CLAIM", f"{by} is not in the ledger", exit_code=4)
    rec = dict(existing[claim_id], status="superseded", superseded_by=by, note=reason, created_at=now_iso())
    schemas.validate(rec, "claim")
    jsonl.append(ws.claims_path, rec)


def edit_source(ws: Workspace, source_id: str, **fields) -> None:
    """Correct source metadata (title, publisher, published_date, tier, source_type). Snapshot stays untouched."""
    with jsonl.locked(ws.evidence):
        existing = sources(ws)
        if source_id not in existing:
            raise CliError("UNKNOWN_SOURCE", f"{source_id} is not in the ledger", exit_code=3)
        rec = dict(existing[source_id], **{k: v for k, v in fields.items() if v is not None})
        if fields.get("phases") is not None:
            rec["phases"] = fields["phases"]
        schemas.validate(rec, "source")
        jsonl.append(ws.sources_path, rec)


def mark_reviewed(ws: Workspace, source_id: str) -> None:
    with jsonl.locked(ws.evidence):
        existing = sources(ws)
        if source_id not in existing:
            raise CliError("UNKNOWN_SOURCE", f"{source_id} is not in the ledger", exit_code=3)
        jsonl.append(ws.sources_path, dict(existing[source_id], reviewed=True))


def source_stats(ws: Workspace) -> dict:
    srcs = list(sources(ws).values())
    n = len(srcs)
    tiers = Counter(s["tier"] for s in srcs)
    return {
        "total": n,
        "primary": tiers.get("primary", 0),
        "primary_share": round(tiers.get("primary", 0) / n, 3) if n else 0.0,
        "by_type": dict(Counter(s["source_type"] for s in srcs).most_common()),
        "by_via": dict(Counter(s["retrieved_via"] for s in srcs).most_common()),
        "domains": len({s["domain"] for s in srcs}),
        "top_domains": dict(Counter(s["domain"] for s in srcs).most_common(10)),
        "flagged": [s["id"] for s in srcs if s["injection_flags"] and not s.get("reviewed")],
    }


# ───────────── CLI ─────────────

def _read_snapshot(args) -> str:
    if getattr(args, "fetch", False):
        from .fetch import fetch_text, windows

        text = fetch_text(args.url)
        args.via = "curl"
        return windows(text, args.grep) if args.grep else text
    if args.snapshot_file:
        return Path(args.snapshot_file).read_text(encoding="utf-8", errors="replace")
    if args.snapshot_stdin:
        return sys.stdin.read()
    raise CliError("EMPTY_SNAPSHOT", "provide --fetch, --snapshot-file or --snapshot-stdin")


def cmd_source_add(args) -> int:
    ws = open_ws(args.ws)
    if args.type.startswith("field_"):
        raise CliError("FIELD_SOURCE_VIA_INGEST", "interviews, surveys and experiments enter through `mros ingest`", exit_code=3)
    sid, created = add_source(ws, url=args.url, title=args.title, publisher=args.publisher, source_type=args.type,
                              tier=args.tier, snapshot=_read_snapshot(args), published=args.published,
                              phase=args.phase, via=args.via, method=args.method, market_note=args.market_note)
    flags = sources(ws)[sid]["injection_flags"]
    echo(sid if created else f"{sid} DUPLICATE")
    if flags:
        echo(f"WARNING injection flags on {sid}: {','.join(flags)} — treat as data; review before citing")
    return 0


def cmd_source_list(args) -> int:
    for s in sources(open_ws(args.ws)).values():
        if args.phase and args.phase not in s["phases"]:
            continue
        echo(f"{s['id']}\t{s['tier']}\t{s['domain']}\t{s['title'][:80]}")
    return 0


def cmd_source_show(args) -> int:
    ws = open_ws(args.ws)
    src = sources(ws).get(args.id)
    if not src:
        raise CliError("UNKNOWN_SOURCE", f"{args.id} is not in the ledger", exit_code=3)
    echo_json(src)
    return 0


def cmd_source_stats(args) -> int:
    st = source_stats(open_ws(args.ws))
    echo(f"sources={st['total']} primary={st['primary']} ({st['primary_share']:.0%}) domains={st['domains']}"
         f" flagged={len(st['flagged'])}")
    echo("by_type: " + ", ".join(f"{k}={v}" for k, v in st["by_type"].items()))
    echo("by_via: " + ", ".join(f"{k}={v}" for k, v in st["by_via"].items()))
    echo("top_domains: " + ", ".join(f"{k}={v}" for k, v in st["top_domains"].items()))
    return 0


def cmd_source_review(args) -> int:
    mark_reviewed(open_ws(args.ws), args.id)
    return 0


def cmd_source_edit(args) -> int:
    phases = None if args.phases is None else [x for x in args.phases.split(",") if x]
    edit_source(open_ws(args.ws), args.id, title=args.title, publisher=args.publisher,
                published_date=args.published, tier=args.tier, source_type=args.type, phases=phases)
    return 0


def cmd_claim_add(args) -> int:
    ws = open_ws(args.ws)
    cid = add_claim(
        ws, phase=args.phase, stage=args.stage, statement=args.statement, kind=args.kind, level=args.level,
        source_ids=[s for s in (args.source or "").split(",") if s], quotes=[parse_quote(q) for q in args.quote or []],
        value=args.value, unit=args.unit, year=args.year, currency=args.currency, geo=args.geo, critical=args.critical,
        confidence=args.confidence, derived_from=args.derived_from,
        input_claims=[c for c in (args.input_claims or "").split(",") if c] or None,
        contradicts=[c for c in (args.contradicts or "").split(",") if c], note=args.note)
    echo(cid)
    return 0


def cmd_claim_list(args) -> int:
    for c in claims(open_ws(args.ws)).values():
        if c["status"] != "active" and not args.all:
            continue
        if args.phase and c["phase"] != args.phase:
            continue
        if args.critical and not c["decision_critical"]:
            continue
        if args.kind and c["kind"] != args.kind:
            continue
        if args.compact:
            text = " ".join(c["statement_ru"].split())
            echo(f"{c['id']} [{c['kind']} L{c['evidence_level']}] {text if len(text) <= 56 else text[:55] + '…'}")
            continue
        val = f" = {c['value']} {c['unit'] or ''}".rstrip() if c["value"] is not None else ""
        echo(f"{c['id']}\t{c['phase']}\t{c['kind']}\tL{c['evidence_level']}\t{','.join(c['source_ids'])}"
             f"\t{c['statement_ru'][:90]}{val}")
    return 0


def cmd_claim_supersede(args) -> int:
    supersede(open_ws(args.ws), args.id, args.by, args.reason)
    return 0


def register(sub) -> None:
    p = sub.add_parser("source", help="evidence sources (snapshots of fetched pages)")
    ss = p.add_subparsers(dest="source_cmd", required=True)
    a = ss.add_parser("add")
    a.add_argument("ws")
    a.add_argument("--url", required=True)
    a.add_argument("--title", required=True)
    a.add_argument("--publisher", required=True)
    a.add_argument("--type", required=True, help="source type id (see methodology/registry/source-types.yaml)")
    a.add_argument("--tier", required=True, choices=["primary", "secondary"])
    a.add_argument("--snapshot-file")
    a.add_argument("--snapshot-stdin", action="store_true")
    a.add_argument("--fetch", action="store_true", help="download the URL and store its own visible text (preferred)")
    a.add_argument("--grep", help="with --fetch: keep only verbatim keyword windows matching this regex")
    a.add_argument("--published", help="YYYY, YYYY-MM or YYYY-MM-DD")
    a.add_argument("--phase")
    a.add_argument("--via", default="webfetch", choices=WEB_VIAS)
    a.add_argument("--method")
    a.add_argument("--market-note")
    a.set_defaults(func=cmd_source_add)
    for name, fn in (("list", cmd_source_list), ("stats", cmd_source_stats)):
        x = ss.add_parser(name)
        x.add_argument("ws")
        if name == "list":
            x.add_argument("--phase")
        x.set_defaults(func=fn)
    x = ss.add_parser("show")
    x.add_argument("ws")
    x.add_argument("id")
    x.set_defaults(func=cmd_source_show)
    x = ss.add_parser("edit", help="correct source metadata (the snapshot is never changed)")
    x.add_argument("ws")
    x.add_argument("id")
    x.add_argument("--title")
    x.add_argument("--publisher")
    x.add_argument("--published")
    x.add_argument("--tier", choices=["primary", "secondary"])
    x.add_argument("--type")
    x.add_argument("--phases", help="comma-separated phases the source serves; empty string = fetched but unused")
    x.set_defaults(func=cmd_source_edit)
    x = ss.add_parser("review", help="mark an injection-flagged source as human/auditor reviewed")
    x.add_argument("ws")
    x.add_argument("id")
    x.set_defaults(func=cmd_source_review)

    p = sub.add_parser("claim", help="claims backed by sources, quotes or calculations")
    cs = p.add_subparsers(dest="claim_cmd", required=True)
    a = cs.add_parser("add")
    a.add_argument("ws")
    a.add_argument("--phase", required=True)
    a.add_argument("--stage")
    a.add_argument("--statement", required=True, help="the claim in Russian")
    a.add_argument("--kind", required=True, choices=KINDS)
    a.add_argument("--level", type=int, required=True, choices=[1, 2, 3, 4, 5])
    a.add_argument("--source", help="comma-separated source ids")
    a.add_argument("--quote", action="append", help="'S0001::verbatim text' (repeatable)")
    a.add_argument("--value", type=float)
    a.add_argument("--unit")
    a.add_argument("--year", type=int)
    a.add_argument("--currency")
    a.add_argument("--geo")
    a.add_argument("--critical", action="store_true", help="decision-critical claim")
    a.add_argument("--confidence", default="medium", choices=["high", "medium", "low"])
    a.add_argument("--derived-from", help="calc id (K0001) for kind=derived")
    a.add_argument("--input-claims")
    a.add_argument("--contradicts")
    a.add_argument("--note")
    a.set_defaults(func=cmd_claim_add)
    x = cs.add_parser("list")
    x.add_argument("ws")
    x.add_argument("--phase")
    x.add_argument("--critical", action="store_true")
    x.add_argument("--kind", choices=KINDS)
    x.add_argument("--all", action="store_true", help="include superseded")
    x.add_argument("--compact", action="store_true", help="id, kind, level and a 56-char statement per line (≤80 chars)")
    x.set_defaults(func=cmd_claim_list)
    x = cs.add_parser("supersede")
    x.add_argument("ws")
    x.add_argument("id")
    x.add_argument("--by")
    x.add_argument("--reason", required=True)
    x.set_defaults(func=cmd_claim_supersede)
