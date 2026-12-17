"""Load, validate and query the methodology registry (methodology/registry/*.yaml)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import jsonschema
import yaml

from .console import CliError, echo, echo_json
from .paths import registry_dir, schemas_dir

FILES = {
    "stages": ("stages.yaml", "stagesFile"),
    "tracks": ("tracks.yaml", "tracksFile"),
    "scorecard": ("scorecard.yaml", "scorecardFile"),
    "evidence": ("evidence-levels.yaml", "evidenceFile"),
    "source_types": ("source-types.yaml", "sourceTypesFile"),
}

MARKETING_IDS = [
    "M-A1", "M-A2", "M-B3", "M-B4", "M-B5", "M-B6", "M-C7", "M-C8", "M-C9", "M-C10",
    "M-C11", "M-C12", "M-D13", "M-D14", "M-D15",
]
DISCOVERY_IDS = [f"D{i}" for i in range(1, 9)]
PHASE_IDS = [f"F{i}" for i in range(9)]
GATE_IDS = [f"G{i}" for i in range(9)]


def _load_yaml(path: Path) -> Any:
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


@lru_cache(maxsize=1)
def _schema() -> dict:
    with (schemas_dir() / "registry.schema.json").open(encoding="utf-8") as fh:
        return json.load(fh)


@dataclass(frozen=True)
class Registry:
    stages: dict[str, dict]
    tracks: dict
    scorecard: dict
    evidence: dict
    source_types: dict

    def stage(self, stage_id: str) -> dict:
        try:
            return self.stages[stage_id]
        except KeyError as exc:
            raise CliError("UNKNOWN_STAGE", f"no stage '{stage_id}' in registry") from exc

    def phases(self, track: str = "e2e") -> list[dict]:
        if track != "e2e":
            raise CliError("NO_PHASES", f"track '{track}' is stage-based, not phase-based")
        return self.tracks["tracks"]["e2e"]["phases"]

    def phase(self, phase_id: str) -> dict:
        for ph in self.phases():
            if ph["id"] == phase_id:
                return ph
        raise CliError("UNKNOWN_PHASE", f"no phase '{phase_id}' in e2e track")

    def track_units(self, track: str) -> list[str]:
        """Ordered unit IDs a workspace of this track walks through (phases or stages)."""
        tr = self.tracks["tracks"]
        if track in ("e2e", "quick4w"):
            return [ph["id"] for ph in tr["e2e"]["phases"]]
        if track == "marketing":
            return [s for block in tr["marketing"]["blocks"] for s in block["stages"]]
        if track == "discovery":
            return list(tr["discovery"]["stages"])
        raise CliError("UNKNOWN_TRACK", f"track '{track}' is not one of e2e, marketing, discovery, quick4w")


def task_text(task: Any) -> str:
    return task["text"] if isinstance(task, dict) else task


def validate_raw(raw: dict[str, Any]) -> list[str]:
    """Return a list of human-readable problems; empty means valid."""
    schema = _schema()
    problems: list[str] = []
    for key, (fname, defname) in FILES.items():
        sub = {"$ref": f"#/$defs/{defname}", "$defs": schema["$defs"]}
        validator = jsonschema.Draft202012Validator(sub)
        for error in sorted(validator.iter_errors(raw[key]), key=lambda e: list(e.path)):
            loc = "/".join(str(p) for p in error.path)
            problems.append(f"{fname}: {loc or '<root>'}: {error.message}")
    if problems:
        return problems

    ids = [s["id"] for s in raw["stages"]["stages"]]
    if len(ids) != len(set(ids)):
        problems.append("stages.yaml: duplicate stage ids")
    known = set(ids)
    for s in raw["stages"]["stages"]:
        for ref in s["inputs_from"]:
            if ref not in known:
                problems.append(f"stages.yaml: {s['id']}.inputs_from references unknown stage {ref}")
    tracks = raw["tracks"]["tracks"]
    for ph in tracks["e2e"]["phases"]:
        for ref in ph["stages"]:
            if ref not in known:
                problems.append(f"tracks.yaml: {ph['id']} references unknown stage {ref}")
    for block in tracks["marketing"]["blocks"]:
        for ref in block["stages"]:
            if ref not in known:
                problems.append(f"tracks.yaml: marketing block {block['id']} references unknown stage {ref}")
    for ref in tracks["discovery"]["stages"]:
        if ref not in known:
            problems.append(f"tracks.yaml: discovery references unknown stage {ref}")
    if [p["id"] for p in tracks["e2e"]["phases"]] != PHASE_IDS:
        problems.append("tracks.yaml: e2e phases must be exactly F0…F8 in order")
    if [p["gate"]["id"] for p in tracks["e2e"]["phases"]] != GATE_IDS:
        problems.append("tracks.yaml: gates must be exactly G0…G8 in order")
    weights = sum(c["weight"] for c in raw["scorecard"]["criteria"])
    if weights != 100:
        problems.append(f"scorecard.yaml: weights sum to {weights}, expected 100")
    return problems


def load_raw() -> dict[str, Any]:
    base = registry_dir()
    return {key: _load_yaml(base / fname) for key, (fname, _) in FILES.items()}


@lru_cache(maxsize=1)
def load() -> Registry:
    raw = load_raw()
    problems = validate_raw(raw)
    if problems:
        raise CliError("REGISTRY_INVALID", "; ".join(problems[:5]))
    return Registry(
        stages={s["id"]: s for s in raw["stages"]["stages"]},
        tracks=raw["tracks"],
        scorecard=raw["scorecard"],
        evidence=raw["evidence"],
        source_types=raw["source_types"],
    )


def counts(reg: Registry) -> dict[str, int]:
    stages = list(reg.stages.values())
    phases = reg.phases()
    return {
        "marketing": sum(1 for s in stages if s["track"] == "marketing"),
        "discovery": sum(1 for s in stages if s["track"] == "discovery"),
        "e2e_phases": len(phases),
        "gates": len({p["gate"]["id"] for p in phases}),
        "scorecard_criteria": len(reg.scorecard["criteria"]),
        "evidence_levels": len(reg.evidence["levels"]),
    }


def show_lines(reg: Registry, unit_id: str) -> list[str]:
    """Compact, line-oriented description of a stage or phase (for humans and agent briefs)."""
    if unit_id.startswith("F"):
        ph = reg.phase(unit_id)
        lines = [f"{ph['id']} — {ph['title_ru']}", f"question: {ph['main_question_ru']}",
                 f"stages: {', '.join(ph['stages'])} · autonomy: {ph['autonomy']} · duration: {ph['duration_ru']}",
                 "tasks:"]
        lines += [f"  {i}. {t}" for i, t in enumerate(ph["tasks"], 1)]
        lines.append("artifacts: " + "; ".join(ph["artifacts"]))
        lines.append(f"gate {ph['gate']['id']}: {ph['gate']['text_ru']}")
        for th in ph["gate"]["thresholds"]:
            lines.append(f"  threshold: {th['metric']} {th['op']} {th['value']} {th.get('unit', '')}".rstrip())
        if "returns" in ph:
            lines.append(f"returns to {ph['returns']['to']}: {ph['returns']['when_ru']}")
        return lines
    st = reg.stage(unit_id)
    lines = [f"{st['id']} — {st['title_ru']} ({st['title_en']})", f"why: {st['why_ru']}",
             f"methods: {', '.join(st['methods'])}", f"artifacts: {', '.join(st['artifacts'])}",
             f"autonomy: {st['autonomy']} · inputs_from: {', '.join(st['inputs_from']) or '—'}"]
    if st.get("formula"):
        lines.append(f"formula: {st['formula']}")
    lines.append("tasks:")
    lines += [f"  {i}. {task_text(t)}" for i, t in enumerate(st["tasks"], 1)]
    if st["self_questions"]:
        lines.append("self-questions: " + " | ".join(st["self_questions"]))
    lines.append(f"gate: {st['gate']['text_ru']}")
    if st["typical_errors"]:
        lines.append("typical errors: " + "; ".join(st["typical_errors"]))
    return lines


def public_name(unit_id: str, reg: Registry | None = None) -> str:
    """Human name of a unit: e2e phases have public_name_ru, marketing/discovery stages fall back to title_ru."""
    reg = reg or load()
    if unit_id in PHASE_IDS:
        return reg.phase(unit_id)["public_name_ru"]
    if unit_id in GATE_IDS:
        return reg.phase("F" + unit_id[1:])["gate"]["public_name_ru"]
    return reg.stage(unit_id)["title_ru"]


def explain(unit_id: str, reg: Registry | None = None) -> dict:
    reg = reg or load()
    ph = reg.phase(unit_id)
    gate = ph["gate"]
    return {"id": ph["id"], "public_name_ru": ph["public_name_ru"], "tagline_ru": ph["tagline_ru"], "icon": ph["icon"],
            "about_ru": ph["about_ru"], "benefit_ru": ph["benefit_ru"], "deliverables_ru": ph["deliverables_ru"],
            "practices": ph["practices"], "human_ru": ph["human_ru"], "duration_ru": ph["duration_ru"],
            "autonomy": ph["autonomy"],
            "gate": {"id": gate["id"], "public_name_ru": gate["public_name_ru"], "question_ru": gate["question_ru"]}}


def explain_all(reg: Registry | None = None) -> list[dict]:
    reg = reg or load()
    return [explain(ph["id"], reg) for ph in reg.phases()]


def explain_lines(item: dict, number: int) -> list[str]:
    lines = [f"Этап {number} из 9 · {item['public_name_ru']} ({item['id']})", item["tagline_ru"], "",
             f"О чём: {item['about_ru']}", f"Зачем: {item['benefit_ru']}", f"Сколько длится: {item['duration_ru']}",
             "Что получите:"]
    lines += [f"  — {d}" for d in item["deliverables_ru"]]
    lines.append("Практики:")
    lines += [f"  — {p['name']}: {p['what_ru']}" for p in item["practices"]]
    lines.append(f"Что делаете вы: {item['human_ru']}")
    g = item["gate"]
    lines.append(f"{g['public_name_ru']} ({g['id']}): {g['question_ru']}")
    return lines


def explain_stage_lines(stage_id: str, reg: Registry) -> list[str]:
    """Marketing and discovery stages have no public description, so explain them from their registry entry."""
    st = reg.stage(stage_id)
    units = reg.track_units(st["track"])
    return [f"Этап {units.index(stage_id) + 1} из {len(units)} · {st['title_ru']} ({stage_id})",
            f"Зачем: {st['why_ru']}", f"Методы: {', '.join(st['methods'])}",
            f"Что получите: {', '.join(st['artifacts'])}", f"Проверка на выходе: {st['gate']['text_ru']}"]


def cmd_explain(args) -> int:
    reg = load()
    if args.unit not in PHASE_IDS + ["all"]:
        if args.json:
            echo_json([reg.stage(args.unit)])
            return 0
        for line in explain_stage_lines(args.unit, reg):
            echo(line)
        return 0
    ids = PHASE_IDS if args.unit == "all" else [args.unit]
    items = [explain(i, reg) for i in ids]
    if args.json:
        echo_json(items)
        return 0
    for n, item in enumerate(items):
        if n:
            echo("")
        for line in explain_lines(item, PHASE_IDS.index(item["id"]) + 1):
            echo(line)
    return 0


def cmd_validate(_args) -> int:
    raw = load_raw()
    problems = validate_raw(raw)
    if problems:
        for p in problems:
            echo(f"ERROR {p}")
        return 1
    load.cache_clear()
    c = counts(load())
    echo(" ".join(f"{k}={v}" for k, v in c.items()))
    return 0


def cmd_list(args) -> int:
    reg = load()
    if args.track in (None, "e2e", "quick4w"):
        for ph in reg.phases():
            echo(f"{ph['id']}\t{ph['title_ru']}\t[{', '.join(ph['stages'])}]")
    if args.track in (None, "marketing", "discovery"):
        for s in reg.stages.values():
            if args.track in (None, s["track"]):
                echo(f"{s['id']}\t{s['title_ru']}\t{s['autonomy']}")
    return 0


def cmd_show(args) -> int:
    for line in show_lines(load(), args.id):
        echo(line)
    return 0


def register(sub) -> None:
    p = sub.add_parser("registry", help="inspect and validate the methodology registry")
    rs = p.add_subparsers(dest="registry_cmd", required=True)
    rs.add_parser("validate", help="validate all registry files").set_defaults(func=cmd_validate)
    pl = rs.add_parser("list", help="list stages/stages")
    pl.add_argument("--track", choices=["e2e", "marketing", "discovery", "quick4w"])
    pl.set_defaults(func=cmd_list)
    ps = rs.add_parser("show", help="show one stage (M-B5, D3) or phase (F1)")
    ps.add_argument("id")
    ps.set_defaults(func=cmd_show)
    pe = sub.add_parser("explain", help="plain-language description of a stage (F1, M-B5, D3) or of the nine e2e stages")
    pe.add_argument("unit", nargs="?", default="all", choices=PHASE_IDS + MARKETING_IDS + DISCOVERY_IDS + ["all"],
                    metavar="unit")
    pe.add_argument("--json", action="store_true")
    pe.set_defaults(func=cmd_explain)
