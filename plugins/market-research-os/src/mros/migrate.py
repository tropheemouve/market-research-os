"""`mros migrate`: convert a v0.1 workspace (ledger/, phases/) to the v0.2 layout (evidence/, stages/)."""

from __future__ import annotations

import json
from pathlib import Path
from string import Template

from .console import CliError, echo
from .paths import templates_dir

# old name → new name inside a workspace
RENAMES = [("ledger", "evidence"), ("phases", "stages")]


def _rewrite_paths(path: Path, field: str, old: str, new: str) -> int:
    """Rewrite one path field in a JSONL ledger file (same records, new prefix)."""
    if not path.exists():
        return 0
    lines, changed = [], 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        if str(rec.get(field, "")).startswith(old):
            rec[field] = new + rec[field][len(old):]
            changed += 1
        lines.append(json.dumps(rec, ensure_ascii=False, sort_keys=True))
    if changed:
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return changed


def _missing_lock(root: Path) -> str | None:
    """First unit id when it is DONE and has no thresholds lock yet (v0.1 workspaces predate the lock)."""
    state_path = root / "state.json"
    if not state_path.exists():
        return None
    units = json.loads(state_path.read_text(encoding="utf-8"))["units"]
    first = units[0] if units else None
    stages = root / "stages" if (root / "stages").exists() else root / "phases"
    if first and first["status"] == "DONE" and not (stages / first["id"] / "thresholds.lock.json").exists():
        return first["id"]
    return None


def migrate(root: Path, dry_run: bool = False) -> list[str]:
    if not (root / "config.yaml").exists():
        raise CliError("WS_NOT_FOUND", f"no workspace at {root} (config.yaml missing)")
    done = []
    for old, new in RENAMES:
        src, dst = root / old, root / new
        if src.is_dir() and not dst.exists():
            done.append(f"{old}/ → {new}/")
            if not dry_run:
                src.rename(dst)
        elif src.is_dir() and dst.exists():
            raise CliError("MIGRATE_CONFLICT", f"both {old}/ and {new}/ exist in {root}; merge them by hand")
    if not dry_run:
        n = _rewrite_paths(root / "evidence" / "sources.jsonl", "snapshot", "ledger/", "evidence/")
        if n:
            done.append(f"evidence/sources.jsonl: {n} snapshot paths")
        n = _rewrite_paths(root / "evidence" / "calcs.jsonl", "output_file", "phases/", "stages/")
        if n:
            done.append(f"evidence/calcs.jsonl: {n} output paths")
    lock = _missing_lock(root)
    if lock:
        done.append(f"stages/{lock}/thresholds.lock.json (framing stage already done: thresholds locked as they are now)")
        if not dry_run:
            from . import state
            from .workspace import Workspace

            state.write_thresholds_lock(Workspace(root), lock)
    readme = root / "README.md"
    if not readme.exists():
        done.append("README.md")
        if not dry_run:
            import yaml

            cfg = yaml.safe_load((root / "config.yaml").read_text(encoding="utf-8"))
            tpl = (templates_dir() / "workspace" / "README.md").read_text(encoding="utf-8")
            readme.write_text(Template(tpl).safe_substitute(title=cfg.get("title", root.name),
                                                            slug=cfg.get("slug", root.name)), encoding="utf-8")
    return done


def cmd_migrate(args) -> int:
    done = migrate(Path(args.workspace).resolve(), args.dry_run)
    if not done:
        echo("nothing to migrate")
    for line in done:
        echo(("would move " if args.dry_run else "moved ") + line)
    return 0


def register(sub) -> None:
    p = sub.add_parser("migrate", help="convert a v0.1 workspace (ledger/, phases/) to evidence/ and stages/")
    p.add_argument("workspace")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(func=cmd_migrate)
