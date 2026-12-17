"""Cross-run knowledge base: knowledge/entities/<type>/<slug>.json with TTL, reused across research directions."""

from __future__ import annotations

import json
import os
from datetime import date, timedelta
from pathlib import Path

from . import ledger, schemas
from .clock import today
from .console import CliError, echo, echo_json
from .paths import project_root
from .workspace import open_ws

TYPES = ["competitor", "alternative", "market", "segment", "benchmark", "regulation"]
DEFAULT_TTL = {"competitor": 60, "alternative": 90, "market": 90, "segment": 90, "benchmark": 180, "regulation": 180}


def kb_root() -> Path:
    override = os.environ.get("MROS_KB_DIR")
    return Path(override) if override else project_root() / "knowledge" / "entities"


def entity_path(etype: str, slug: str) -> Path:
    if etype not in TYPES:
        raise CliError("BAD_KB_TYPE", f"type must be one of {', '.join(TYPES)}")
    return kb_root() / etype / f"{slug}.json"


def load_entity(etype: str, slug: str) -> dict:
    path = entity_path(etype, slug)
    if not path.exists():
        raise CliError("KB_MISS", f"no kb entity {etype}/{slug}", exit_code=1)
    return json.loads(path.read_text(encoding="utf-8"))


def is_stale(entity: dict, on: date | None = None) -> bool:
    fetched = date.fromisoformat(entity["fetched_date"])
    return fetched + timedelta(days=entity["ttl_days"]) < (on or today())


def put(entity: dict) -> Path:
    entity.setdefault("ttl_days", DEFAULT_TTL.get(entity.get("type", ""), 90))
    schemas.validate(entity, "kb-entity")
    path = entity_path(entity["type"], entity["slug"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(entity, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def search(query: str) -> list[tuple[str, str, str]]:
    q = query.casefold()
    hits = []
    for path in sorted(kb_root().glob("*/*.json")):
        ent = json.loads(path.read_text(encoding="utf-8"))
        haystack = " ".join([ent["name"], *ent.get("aliases", []), *(f["statement_ru"] for f in ent["facts"])]).casefold()
        if all(word in haystack for word in q.split()):
            hits.append((ent["type"], ent["slug"], ent["name"]))
    return hits


def import_into(ws_path: str, etype: str, slug: str, phase: str | None = None) -> list[str]:
    """Create workspace sources from a KB entity. Snapshot = the entity's quoted facts for that URL."""
    ws = open_ws(ws_path)
    ent = load_entity(etype, slug)
    if is_stale(ent):
        raise CliError("KB_STALE", f"{etype}/{slug} is STALE (fetched {ent['fetched_date']}); refresh before import")
    created = []
    for src in ent["sources"]:
        facts = [f for f in ent["facts"] if ledger.canonical_url(f["source_url"]) == ledger.canonical_url(src["url"])]
        if not facts:
            continue
        snapshot = "\n\n".join(f"{f['quote']}\n(дата: {f['date']})" for f in facts)
        sid, _ = ledger.add_source(
            ws, url=src["url"], title=src["title"], publisher=src.get("publisher") or ent["name"],
            source_type="kb_" + etype, tier="secondary", snapshot=snapshot, phase=phase, via="kb",
            method=f"kb import {etype}/{slug} (fetched {ent['fetched_date']})")
        created.append(sid)
    return created


def cmd_get(args) -> int:
    ent = load_entity(args.type, args.slug)
    if is_stale(ent):
        echo(f"STALE fetched={ent['fetched_date']} ttl_days={ent['ttl_days']}")
    echo_json(ent)
    return 0


def cmd_put(args) -> int:
    entity = json.loads(Path(args.file).read_text(encoding="utf-8"))
    echo(str(put(entity)))
    return 0


def cmd_search(args) -> int:
    for etype, slug, name in search(args.query):
        echo(f"{etype}/{slug}\t{name}")
    return 0


def cmd_import(args) -> int:
    for sid in import_into(args.ws, args.type, args.slug, args.phase):
        echo(sid)
    return 0


def register(sub) -> None:
    p = sub.add_parser("kb", help="cross-run knowledge base")
    ks = p.add_subparsers(dest="kb_cmd", required=True)
    x = ks.add_parser("get")
    x.add_argument("type", choices=TYPES)
    x.add_argument("slug")
    x.set_defaults(func=cmd_get)
    x = ks.add_parser("put")
    x.add_argument("file")
    x.set_defaults(func=cmd_put)
    x = ks.add_parser("search")
    x.add_argument("query")
    x.set_defaults(func=cmd_search)
    x = ks.add_parser("import")
    x.add_argument("ws")
    x.add_argument("type", choices=TYPES)
    x.add_argument("slug")
    x.add_argument("--phase")
    x.set_defaults(func=cmd_import)
