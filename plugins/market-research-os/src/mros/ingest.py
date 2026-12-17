"""`mros ingest`: bring human field data (interviews, surveys, experiments) into the evidence ledger.

Each item becomes a source with retrieved_via=human (or synthetic in labelled demo workspaces) and its own
pseudo-domain, so independent respondents count as independent sources.
"""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

import yaml

from . import ledger, schemas
from .checks import pii
from .console import CliError, echo
from .workspace import Workspace, open_ws


def _via(ws: Workspace, synthetic: bool) -> str:
    if synthetic and not ws.config().get("synthetic"):
        raise CliError("SYNTHETIC_IN_REAL_WS", "--synthetic is only allowed in workspaces marked synthetic: true")
    return "synthetic" if synthetic else "human"


def _next(dirpath: Path, prefix: str, ext: str) -> str:
    dirpath.mkdir(parents=True, exist_ok=True)
    nums = [int(p.stem[len(prefix):]) for p in dirpath.glob(f"{prefix}*{ext}") if p.stem[len(prefix):].isdigit()]
    return f"{prefix}{(max(nums) + 1 if nums else 1):03d}"


def ingest_interview(ws: Workspace, file: Path, segment: str, date: str, respondent: str,
                     interviewers: str | None = None, phase: str = "F2", synthetic: bool = False,
                     allow_pii: bool = False) -> tuple[str, str]:
    text = file.read_text(encoding="utf-8").strip()
    if len(text) < 200:
        raise CliError("TRANSCRIPT_TOO_SHORT", f"{file} has {len(text)} chars; a transcript needs real content")
    hits = pii.find(text)
    if hits and not allow_pii:
        shown = "; ".join(f"line {n} {kind} {m}" for n, kind, m in hits[:5])
        raise CliError("PII_DETECTED", f"{file.name}: personal data found ({shown}). Replace it with the respondent "
                                       f"code and retry, or pass --allow-pii if the respondent agreed in writing")
    iid = _next(ws.root / "field" / "interviews", "I", ".md")
    header = (f"---\nid: {iid}\nsegment: {segment}\ndate: {date}\nrespondent: {respondent}\n"
              f"interviewers: {interviewers or ''}\nsource_file: {file.name}\n---\n\n")
    (ws.root / "field" / "interviews" / f"{iid}.md").write_text(header + text + "\n", encoding="utf-8")
    sid, _ = ledger.add_source(
        ws, url=f"field://interview-{iid.lower()}.field/{ws.root.name}", title=f"Интервью {iid} · {segment}",
        publisher="Полевое интервью", source_type="field_interview", tier="primary", snapshot=text,
        published=date[:10], phase=phase, via=_via(ws, synthetic), method=f"глубинное интервью, респондент {respondent}")
    return iid, sid


def load_codebook(path: Path) -> dict:
    cb = yaml.safe_load(path.read_text(encoding="utf-8"))
    schemas.validate(cb, "survey-codebook")
    return cb


def ingest_survey(ws: Workspace, file: Path, codebook: Path, phase: str = "F3", synthetic: bool = False) -> str:
    cb = load_codebook(codebook)
    raw = file.read_text(encoding="utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(raw)))
    if not rows:
        raise CliError("EMPTY_SURVEY", f"{file} has no rows")
    cols = set(rows[0].keys())
    missing = [c["name"] for c in cb["columns"] if c.get("required", True) and c["name"] not in cols]
    if missing:
        raise CliError("SURVEY_COLUMNS_MISSING", f"columns required by the codebook are missing: {', '.join(missing)}")
    for col in cb["columns"]:
        allowed = col.get("values")
        if col.get("type") == "categorical" and allowed and col["name"] in cols:
            bad = sorted({r[col["name"]] for r in rows} - set(map(str, allowed)) - {""})
            if bad:
                raise CliError("SURVEY_BAD_VALUES", f"column {col['name']} has values outside the codebook: {bad[:5]}")
    dest = ws.root / "field" / "surveys"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / f"{cb['name']}.csv").write_text(raw, encoding="utf-8")
    (dest / f"{cb['name']}.codebook.yaml").write_text(codebook.read_text(encoding="utf-8"), encoding="utf-8")
    summary = (f"Опрос {cb['name']}: {len(rows)} ответов. Генеральная совокупность: {cb['population']}. "
               f"Источник выборки: {cb['sample_source']}. Смещение источника: {cb['bias_note']}.\n\n" + raw)
    sid, _ = ledger.add_source(
        ws, url=f"field://survey-{cb['name'].lower()}.field/{ws.root.name}", title=f"Опрос {cb['name']}",
        publisher="Полевой опрос", source_type="field_survey", tier="primary", snapshot=summary,
        published=cb.get("fielded"), phase=phase, via=_via(ws, synthetic), method=f"опрос, n={len(rows)}")
    return sid


LEGACY_CARD_KEYS = {"id": "hypothesis_id", "learned": "what_we_learned_ru", "decision": "decision_ru"}


def upgrade_card(card: dict) -> dict:
    """v0.1 cards used id/learned/decision; v0.2 names them explicitly and adds next_action_ru."""
    return {LEGACY_CARD_KEYS.get(k, k): v for k, v in card.items()}


def learning_card_text(card: dict) -> str:
    metrics = "\n".join(f"{k}: {v}" for k, v in card["metrics"].items())
    return (f"Гипотеза №: {card['hypothesis_id']}\nМы верили, что {card['believed']}\nМы наблюдали {card['observed']}\n"
            f"Метрики:\n{metrics}\nУровень доказательства: {card['evidence_level']}\n"
            f"Мы поняли, что {card['what_we_learned_ru']}\nПоэтому мы {card['decision_ru']}\n"
            f"Следующий шаг: {card['next_action_ru']}\n")


def ingest_experiment(ws: Workspace, file: Path, phase: str = "F5", synthetic: bool = False) -> tuple[str, list[str]]:
    card = upgrade_card(json.loads(file.read_text(encoding="utf-8")))
    schemas.validate(card, "learning-card")
    eid = _next(ws.root / "field" / "experiments", "E", ".json")
    (ws.root / "field" / "experiments" / f"{eid}.json").write_text(
        json.dumps(card, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    text = learning_card_text(card)
    sid, _ = ledger.add_source(
        ws, url=f"field://experiment-{eid.lower()}.field/{ws.root.name}", title=f"Эксперимент {eid}: {card['hypothesis_id']}",
        publisher="Полевой эксперимент", source_type="field_experiment", tier="primary", snapshot=text,
        published=card.get("date"), phase=phase, via=_via(ws, synthetic), method=card.get("method"))
    claim_ids = []
    for name, value in card["metrics"].items():
        numeric = float(value) if isinstance(value, int | float) else None
        claim_ids.append(ledger.add_claim(
            ws, phase=phase, stage=card.get("stage"), statement=f"{card['hypothesis_id']}: {name} — {value}", kind="fact",
            level=int(card["evidence_level"]), quotes=[{"source_id": sid, "text": f"{name}: {value}"}],
            value=numeric, unit=card.get("units", {}).get(name), critical=bool(card.get("critical")),
            confidence="medium"))
    return eid, claim_ids


def cmd_ingest(args) -> int:
    ws = open_ws(args.ws)
    path = Path(args.file)
    if not path.exists():
        raise CliError("FILE_NOT_FOUND", f"{path} not found")
    if args.kind == "interview":
        if not (args.segment and args.date and args.respondent):
            raise CliError("MISSING_INPUT", "interview needs --segment, --date and --respondent")
        iid, sid = ingest_interview(ws, path, args.segment, args.date, args.respondent, args.interviewers,
                                    args.phase or "F2", args.synthetic, args.allow_pii)
        echo(f"{iid} {sid}")
    elif args.kind == "survey":
        if not args.codebook:
            raise CliError("MISSING_INPUT", "survey needs --codebook")
        echo(ingest_survey(ws, path, Path(args.codebook), args.phase or "F3", args.synthetic))
    else:
        eid, cids = ingest_experiment(ws, path, args.phase or "F5", args.synthetic)
        echo(f"{eid} {' '.join(cids)}")
    return 0


def register(sub) -> None:
    p = sub.add_parser("ingest", help="ingest field data: interview transcript, survey CSV, experiment learning card")
    p.add_argument("ws")
    p.add_argument("kind", choices=["interview", "survey", "experiment"])
    p.add_argument("file")
    p.add_argument("--segment")
    p.add_argument("--date")
    p.add_argument("--respondent")
    p.add_argument("--interviewers")
    p.add_argument("--codebook")
    p.add_argument("--phase")
    p.add_argument("--synthetic", action="store_true", help="only in workspaces marked synthetic (demo data)")
    p.add_argument("--allow-pii", action="store_true", help="ingest a transcript that contains personal data")
    p.set_defaults(func=cmd_ingest)
