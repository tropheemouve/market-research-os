"""Research workspaces: research/<slug>/ with config, charter, state, evidence, stages, field data and index.html."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from string import Template

import yaml

from . import registry, schemas
from .clock import now_iso
from .console import CliError, echo
from .paths import project_root, templates_dir

DEFAULT_BUDGETS = {"max_searches_per_question": 8, "max_fetches_per_question": 6, "max_parallel_agents": 4,
                   "tokens_per_unit": 300_000}
SLUG_RE = re.compile(r"^[a-z0-9_][a-z0-9_-]*$")


@dataclass(frozen=True)
class Workspace:
    root: Path

    @property
    def config_path(self) -> Path:
        return self.root / "config.yaml"

    @property
    def evidence(self) -> Path:
        return self.root / "evidence"

    @property
    def sources_path(self) -> Path:
        return self.evidence / "sources.jsonl"

    @property
    def claims_path(self) -> Path:
        return self.evidence / "claims.jsonl"

    @property
    def calcs_path(self) -> Path:
        return self.evidence / "calcs.jsonl"

    @property
    def snapshots(self) -> Path:
        return self.evidence / "snapshots"

    @property
    def state_path(self) -> Path:
        return self.root / "state.json"

    @property
    def artifact_path(self) -> Path:
        return self.root / "index.html"

    @property
    def readme_path(self) -> Path:
        return self.root / "README.md"

    def stage_dir(self, unit: str) -> Path:
        return self.root / "stages" / unit

    phase_dir = stage_dir

    def snapshot_path(self, source: dict) -> Path:
        return self.snapshots / Path(source["snapshot"]).name

    def config(self) -> dict:
        with self.config_path.open(encoding="utf-8") as fh:
            return yaml.safe_load(fh)

    def units(self) -> list[str]:
        return registry.load().track_units(self.config()["track"])


def default_thresholds(track: str) -> dict[str, list[dict]]:
    reg = registry.load()
    if track in ("e2e", "quick4w"):
        return {ph["gate"]["id"]: [dict(t) for t in ph["gate"]["thresholds"]] for ph in reg.phases()}
    return {sid: [dict(t) for t in reg.stage(sid)["gate"]["measurable"]] for sid in reg.track_units(track)}


def open_ws(path: str | Path) -> Workspace:
    root = Path(path)
    if not root.is_absolute() and not root.exists():
        candidate = project_root() / root
        root = candidate if candidate.exists() else root
    if not (root / "config.yaml").exists():
        raise CliError("WS_NOT_FOUND", f"no workspace at {path} (config.yaml missing)")
    return Workspace(root.resolve())


def create(slug: str, track: str, title: str, geo: str = "RU", currency: str = "RUB", year: int = 2026,
           root: Path | None = None, force: bool = False) -> Workspace:
    if not SLUG_RE.match(slug):
        raise CliError("BAD_SLUG", "slug must match ^[a-z0-9_][a-z0-9_-]*$")
    base = Path(root) if root else project_root() / "research"
    ws = Workspace((base / slug).resolve())
    if ws.config_path.exists() and not force:
        raise CliError("WS_EXISTS", f"workspace already exists: {ws.root}")
    reg = registry.load()
    units = reg.track_units(track)

    for sub in ("evidence/snapshots", "field/kits", "field/interviews", "field/surveys", "field/experiments",
                "final", "inputs"):
        (ws.root / sub).mkdir(parents=True, exist_ok=True)
    for unit in units:
        (ws.stage_dir(unit) / "findings").mkdir(parents=True, exist_ok=True)
        (ws.stage_dir(unit) / "data").mkdir(parents=True, exist_ok=True)
    for name in ("sources.jsonl", "claims.jsonl", "calcs.jsonl"):
        (ws.evidence / name).touch()

    defaults = yaml.safe_load((templates_dir() / "workspace" / "config.yaml").read_text(encoding="utf-8"))
    config = {
        "slug": slug, "title": title, "track": track, "geo": geo, "currency": currency, "year": int(year),
        "created": now_iso()[:10], "budgets": dict(DEFAULT_BUDGETS, **defaults.get("budgets", {})),
        "gates": {"autonomy": defaults["gates"]["autonomy"], "thresholds": default_thresholds(track)},
        "kill_criteria": list(defaults.get("kill_criteria", [])), "theme": defaults.get("theme", "mindhalla"),
    }
    schemas.validate(config, "config")
    ws.config_path.write_text(yaml.safe_dump(config, allow_unicode=True, sort_keys=False), encoding="utf-8")

    tpl = templates_dir() / "workspace"
    charter = Template((tpl / "charter.md").read_text(encoding="utf-8")).safe_substitute(title=title)
    (ws.root / "charter.md").write_text(charter, encoding="utf-8")
    (ws.root / "hypotheses.yaml").write_text((tpl / "hypotheses.yaml").read_text(encoding="utf-8"), encoding="utf-8")
    readme = Template((tpl / "README.md").read_text(encoding="utf-8")).safe_substitute(title=title, slug=slug)
    ws.readme_path.write_text(readme, encoding="utf-8")

    from . import state  # local import: state depends on workspace

    state.init(ws, slug=slug, title=title, track=track, units=units)
    return ws


def market_definition(ws: Workspace) -> str | None:
    charter = ws.root / "charter.md"
    if not charter.exists():
        return None
    for line in charter.read_text(encoding="utf-8").splitlines():
        if line.startswith("Определение рынка:") and "[клиенты]" not in line:
            return line.split(":", 1)[1].strip()
    return None


def cmd_new(args) -> int:
    ws = create(args.slug, args.track, args.title, args.geo, args.currency, args.year,
                Path(args.root) if args.root else None, args.force)
    echo(str(ws.root))
    return 0


def register(sub) -> None:
    p = sub.add_parser("new", help="create a research workspace")
    p.add_argument("slug")
    p.add_argument("--track", required=True, choices=["e2e", "marketing", "discovery", "quick4w"])
    p.add_argument("--title", required=True)
    p.add_argument("--geo", default="RU")
    p.add_argument("--currency", default="RUB")
    p.add_argument("--year", type=int, default=2026)
    p.add_argument("--root", help="parent directory (default: <project>/research)")
    p.add_argument("--force", action="store_true", help="re-initialize an existing workspace")
    p.set_defaults(func=cmd_new)
