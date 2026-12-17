"""Compact workspace state (state.json ≤ 8 KB, rolling event log) and its STATE.md rendering."""

from __future__ import annotations

import functools
import json
import re

from . import jsonl, schemas
from .clock import now_iso
from .console import CliError, echo
from .workspace import Workspace, open_ws

STATUSES = ["PENDING", "IN_PROGRESS", "AWAITING_FIELD_DATA", "GATE_PENDING", "DONE", "BLOCKED", "SKIPPED"]
MAX_EVENTS = 30
MAX_BYTES = 8 * 1024
MAX_TEXT = 300


def exclusive(func):
    """Serialize read-modify-write of state.json: parallel agents and the page server never lose an update."""
    @functools.wraps(func)
    def wrapper(ws, *args, **kwargs):
        with jsonl.locked(ws.root / "evidence"):
            return func(ws, *args, **kwargs)
    return wrapper


def _clip(text: str | None, n: int = MAX_TEXT) -> str | None:
    if text is None:
        return None
    text = " ".join(text.split())
    return text if len(text) <= n else text[: n - 1] + "…"


def init(ws: Workspace, slug: str, title: str, track: str, units: list[str]) -> dict:
    st = {
        "slug": slug, "title": title, "track": track,
        "units": [{"id": u, "status": "PENDING", "started": None, "completed": None, "note": None, "history": []}
                  for u in units],
        "current": units[0] if units else None, "lock": None, "last_check": None,
        "events": [], "events_folded": {"count": 0, "first_at": None, "last_at": None},
    }
    _add_event(st, f"workspace created ({track}, {len(units)} units)")
    save(ws, st)
    return st


def load(ws: Workspace) -> dict:
    if not ws.state_path.exists():
        raise CliError("STATE_MISSING", f"{ws.state_path} not found")
    try:
        return json.loads(ws.state_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise CliError("STATE_MALFORMED", f"{ws.state_path}: {exc.msg}") from exc


def _add_event(st: dict, text: str) -> None:
    st["events"].append({"at": now_iso(), "text": _clip(text)})
    while len(st["events"]) > MAX_EVENTS:
        old = st["events"].pop(0)
        folded = st["events_folded"]
        folded["count"] += 1
        folded["first_at"] = folded["first_at"] or old["at"]
        folded["last_at"] = old["at"]


def save(ws: Workspace, st: dict) -> None:
    st["last_update"] = now_iso()
    for unit in st["units"]:
        unit["history"] = [_clip(h) for h in unit.get("history", [])][-10:]
    data = json.dumps(st, ensure_ascii=False, indent=1)
    while len(data.encode("utf-8")) > MAX_BYTES and st["events"]:
        st["events"].pop(0)
        st["events_folded"]["count"] += 1
        data = json.dumps(st, ensure_ascii=False, indent=1)
    schemas.validate(st, "state")
    jsonl.write_atomic(ws.state_path, data + "\n")
    jsonl.write_atomic(ws.root / "STATE.md", render_md(st))


def unit(st: dict, unit_id: str) -> dict:
    for u in st["units"]:
        if u["id"] == unit_id:
            return u
    raise CliError("UNKNOWN_UNIT", f"'{unit_id}' is not a unit of this workspace")


@exclusive
def set_status(ws: Workspace, unit_id: str, status: str, note: str | None = None) -> dict:
    if status not in STATUSES:
        raise CliError("BAD_STATUS", f"status must be one of {', '.join(STATUSES)}")
    st = load(ws)
    u = unit(st, unit_id)
    stamp = now_iso()
    if status == "IN_PROGRESS" and not u["started"]:
        u["started"] = stamp
    if status in ("DONE", "SKIPPED"):
        u["completed"] = stamp
    u["history"].append(f"{stamp[:10]} {u['status']}→{status}" + (f": {note}" if note else ""))
    u["status"] = status
    u["note"] = _clip(note)
    if status == "IN_PROGRESS":
        st.pop("stopped", None)  # work resumed on purpose
    st["current"] = next((x["id"] for x in st["units"] if x["status"] not in ("DONE", "SKIPPED")), None)
    _add_event(st, f"{unit_id} → {status}" + (f" ({note})" if note else ""))
    if status == "DONE" and unit_id == st["units"][0]["id"] and write_thresholds_lock(ws, unit_id):
        _add_event(st, f"gate thresholds locked after {unit_id}")
    save(ws, st)
    return st


LOCK_NAME = "thresholds.lock.json"


def write_thresholds_lock(ws: Workspace, first_unit: str) -> bool:
    """Freeze gate thresholds and kill criteria when the framing stage is done (stage-gate: criteria before data).

    Returns True when a lock was written; an existing lock is never overwritten."""
    path = ws.stage_dir(first_unit) / LOCK_NAME
    if path.exists():
        return False
    cfg = ws.config()
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = {"locked_at": now_iso(), "unit": first_unit, "gates": cfg["gates"]["thresholds"],
            "kill_criteria": cfg.get("kill_criteria", [])}
    path.write_text(json.dumps(lock, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return True


@exclusive
def event(ws: Workspace, text: str) -> None:
    st = load(ws)
    _add_event(st, text)
    save(ws, st)


@exclusive
def set_lock(ws: Workspace, phase: str | None) -> None:
    st = load(ws)
    st["lock"] = {"phase": phase, "session_driven": True, "since": now_iso()} if phase else None
    _add_event(st, f"lock {'set on ' + phase if phase else 'released'}")
    save(ws, st)


@exclusive
def record_check(ws: Workspace, phase: str | None, errors: int, warnings: int) -> None:
    st = load(ws)
    st["last_check"] = {"phase": phase, "errors": errors, "warnings": warnings, "at": now_iso()}
    save(ws, st)


def render_md(st: dict) -> str:
    lines = [f"# Состояние исследования — {st['title']}", "",
             f"- Трек: `{st['track']}` · текущий шаг: `{st['current'] or '—'}`",
             f"- Блокировка: {st['lock']['phase'] + ' (сессия)' if st['lock'] else 'нет'}"]
    lc = st["last_check"]
    lines.append(f"- Последняя проверка: {lc['phase'] or 'все'} — ошибок {lc['errors']}, предупреждений {lc['warnings']}"
                 f" ({lc['at']})" if lc else "- Последняя проверка: не запускалась")
    lines += ["", "| Шаг | Статус | Начат | Завершён | Заметка |", "|---|---|---|---|---|"]
    for u in st["units"]:
        lines.append(f"| {u['id']} | {u['status']} | {(u['started'] or '—')[:10]} | {(u['completed'] or '—')[:10]} |"
                     f" {u['note'] or ''} |")
    lines += ["", "## События", ""]
    folded = st["events_folded"]
    if folded["count"]:
        lines.append(f"- … ещё {folded['count']} ранних событий ({folded['first_at']} — {folded['last_at']})")
    lines += [f"- {e['at']} — {e['text']}" for e in st["events"]]
    return "\n".join(lines) + "\n"


def status_lines(st: dict) -> list[str]:
    lines = [f"{st['slug']} [{st['track']}] current={st['current'] or '—'}"
             f" lock={st['lock']['phase'] if st['lock'] else '—'}"
             + (f" STOPPED at {st['stopped']['unit']}" if st.get("stopped") else "")]
    for u in st["units"]:
        lines.append(f"  {u['id']:<7} {u['status']:<20} {u['note'] or ''}".rstrip())
    lc = st["last_check"]
    lines.append(f"last check: {lc['phase'] or 'all'} errors={lc['errors']} warnings={lc['warnings']}" if lc
                 else "last check: never")
    blockers = [u["id"] for u in st["units"] if u["status"] in ("BLOCKED", "GATE_PENDING", "AWAITING_FIELD_DATA")]
    lines.append(f"waiting on human: {', '.join(blockers) if blockers else 'nothing'}")
    return lines[:40]


def _gate_number(unit_id: str) -> str:
    return unit_id[1:] if unit_id[:1] == "F" and unit_id[1:].isdigit() else unit_id


def attention_reason(u: dict) -> str | None:
    """Plain-language reason a unit is waiting for a human, or None."""
    if u["status"] == "GATE_PENDING":
        return f"решение на контрольной точке {_gate_number(u['id'])}"
    if u["status"] == "AWAITING_FIELD_DATA":
        return "нужны полевые данные → field/inbox/"
    if u["status"] == "BLOCKED":
        return u["note"] or "этап остановлен, нужна помощь"
    return None


MARKS = {"DONE": "✓ готово", "SKIPPED": "— пропущен", "IN_PROGRESS": "▶ идёт", "PENDING": "· впереди"}


def friendly_lines(st: dict) -> list[str]:
    from . import registry

    reg = registry.load()
    names = {u["id"]: registry.public_name(u["id"], reg) for u in st["units"]}
    width = max(len(n) for n in names.values())
    lines = [f"{st['title']} · {st['slug']}"]
    for u in st["units"]:
        reason = attention_reason(u)
        mark = f"⏳ ждёт вас: {reason}" if reason else MARKS.get(u["status"], u["status"])
        lines.append(f"  {u['id']:<6} {names[u['id']]:<{width}}  {mark}")
    waiting = [u for u in st["units"] if attention_reason(u)]
    if st.get("stopped"):
        stop = st["stopped"]["unit"]
        lines.append(f"Исследование остановлено на этапе «{names[stop]}» ({stop}). Продолжить: "
                     f"`mros state set <ws> --phase <этап> --status IN_PROGRESS`")
    elif waiting:
        lines.append("Нужно ваше участие: " + "; ".join(f"{names[u['id']]} ({u['id']})" for u in waiting))
    elif st["current"]:
        lines.append(f"Дальше: {names[st['current']]} ({st['current']}) — агенты могут продолжать сами")
    else:
        lines.append("Все этапы пройдены.")
    lc = st["last_check"]
    lines.append(f"Последняя проверка: {lc['phase'] or 'все'} — ошибок {lc['errors']}, предупреждений {lc['warnings']}"
                 if lc else "Последняя проверка этапа: записи нет")
    return lines[:40]


def cmd_show(args) -> int:
    st = load(open_ws(args.ws))
    for line in (status_lines(st) if args.plain else friendly_lines(st)):
        echo(line)
    return 0


DECISIONS = ["advance", "repeat", "pivot", "stop", "field-ready", "skip", "assume"]
DECISION_RU = {"advance": "дальше", "repeat": "повторить этап", "pivot": "сменить курс", "stop": "остановить",
               "field-ready": "полевые данные загружены", "skip": "пропустить этап",
               "assume": "смоделировать на допущениях"}
# Where a stage's conclusions come from: collected evidence, the agent's labelled assumptions, or nothing (skipped).
BASES = ["evidence", "assumptions", "skipped"]
PAGE_READY = ["GATE_PENDING", "AWAITING_FIELD_DATA", "BLOCKED"]  # the page shows buttons only for these
ANY_TIME = ("stop", "skip", "assume", "field-ready")  # a field stage may be replaced before it starts
FIELD_ONLY = ("skip", "assume")  # only stages where people do the work (interviews, surveys, tests) can be replaced


def allowed_decisions(ws: Workspace, unit_id: str) -> list[str]:
    from . import registry

    if unit_id in registry.PHASE_IDS:
        phase = registry.load().phase(unit_id)
        outcomes = list(phase["gate"]["outcomes"])
        if phase.get("autonomy") == "field":
            outcomes += list(FIELD_ONLY)
    else:
        outcomes = ["advance", "repeat", "pivot", "stop"]
    return outcomes + ["field-ready"]


def _record_gate_md(ws: Workspace, unit_id: str, decision: str, note: str | None, stamp: str) -> None:
    path = ws.stage_dir(unit_id) / "gate.md"
    if not path.exists() or decision in ("field-ready", "skip", "assume"):
        return
    text = path.read_text(encoding="utf-8")
    words = f" — {note}" if note else ""
    line = f"Решение: {decision}"
    if re.search(r"^Решение:.*$", text, re.M):
        text = re.sub(r"^Решение:.*$", line, text, count=1, flags=re.M)
    else:
        text = text.rstrip("\n") + "\n" + line + "\n"
    text = text.rstrip("\n") + f"\nЗаметка {stamp[:10]}: решение «{DECISION_RU[decision]}»{words}.\n"
    path.write_text(text, encoding="utf-8")


@exclusive
def decide(ws: Workspace, unit_id: str, decision: str, note: str | None = None, via: str = "cli",
           return_to: str | None = None) -> dict:
    """Apply a human decision at a checkpoint; one path for chat (/research-gate), the page (mros serve) and the CLI."""
    from . import registry

    if decision not in DECISIONS:
        raise CliError("BAD_DECISION", f"decision must be one of {', '.join(DECISIONS)}")
    st = load(ws)
    u = unit(st, unit_id)
    if decision not in allowed_decisions(ws, unit_id):
        raise CliError("BAD_DECISION", f"{decision} is not an outcome of {unit_id}'s checkpoint")
    ready = PAGE_READY if via == "serve" else [s for s in STATUSES if s != "PENDING"]
    if decision not in ANY_TIME and u["status"] not in ready:
        raise CliError("NOT_AT_CHECKPOINT", f"{unit_id} is {u['status']}: there is no checkpoint to decide on yet")
    stamp = now_iso()
    note = _clip(note) if note else None
    record = {"unit": unit_id, "decision": decision, "note": note, "at": stamp, "via": via}
    ws.stage_dir(unit_id).mkdir(parents=True, exist_ok=True)
    (ws.stage_dir(unit_id) / "decision.json").write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n",
                                                         encoding="utf-8")
    _record_gate_md(ws, unit_id, decision, note, stamp)
    label = f"{unit_id} decision: {decision}" + (f" ({note})" if note else "") + f" via {via}"
    if decision == "field-ready":
        u["field_ready"] = True
        _add_event(st, label)
        save(ws, st)
        return st
    if decision in FIELD_ONLY:
        u["basis"] = "skipped" if decision == "skip" else "assumptions"
        u["field_ready"] = False
        save(ws, st)
        if decision == "skip":
            st = set_status(ws, unit_id, "SKIPPED", ("пропущен: " + note) if note else "пропущен по решению человека")
        else:
            st = set_status(ws, unit_id, "IN_PROGRESS",
                            ("на допущениях: " + note) if note else "моделируем на допущениях вместо полевых данных")
    elif decision == "advance":
        st = set_status(ws, unit_id, "DONE", note or "решение: дальше")
    elif decision == "repeat":
        st = set_status(ws, unit_id, "IN_PROGRESS", note or "решение: повторить этап")
    elif decision == "stop":
        st = set_status(ws, unit_id, "DONE", ("стоп: " + note) if note else "стоп")
    else:  # pivot
        target = return_to
        if not target and unit_id in registry.PHASE_IDS:
            target = (registry.load().phase(unit_id).get("returns") or {}).get("to")
        target = target or unit_id
        set_status(ws, unit_id, "DONE", f"pivot → {target}" + (f": {note}" if note else ""))
        st = set_status(ws, target, "IN_PROGRESS", f"возврат после pivot из {unit_id}")
    st = load(ws)
    if decision == "stop":
        st["stopped"] = {"unit": unit_id, "at": stamp}
    _add_event(st, label)
    save(ws, st)
    return st


WAITING = ("GATE_PENDING", "AWAITING_FIELD_DATA")


def wait(ws: Workspace, unit_id: str, timeout: float = 7200, poll: float = 1.0) -> dict | None:
    """Block until a decision for the unit arrives (decision.json newer than the start, status change, field_ready)."""
    import time

    path = ws.stage_dir(unit_id) / "decision.json"
    start_mtime = path.stat().st_mtime if path.exists() else 0.0
    start = load(ws)
    start_status = unit(start, unit_id)["status"]
    start_ready = bool(unit(start, unit_id).get("field_ready"))
    deadline = time.monotonic() + timeout
    while True:
        if path.exists() and path.stat().st_mtime > start_mtime:
            return json.loads(path.read_text(encoding="utf-8"))
        try:
            u = unit(load(ws), unit_id)
        except CliError:
            u = None
        moved = u is not None and u["status"] != start_status and start_status in WAITING
        if u and (moved or (u.get("field_ready") and not start_ready)):
            return {"unit": unit_id, "decision": "field-ready" if u.get("field_ready") else u["status"].lower(),
                    "note": u.get("note"), "via": "state"}
        if time.monotonic() >= deadline:
            return None
        time.sleep(poll)


def cmd_decide(args) -> int:
    st = decide(open_ws(args.ws), args.unit, args.decision, args.note, args.via, args.return_to)
    u = unit(st, args.unit)
    echo(f"DECISION {args.unit} {args.decision} → {u['status']}")
    return 0


def cmd_wait(args) -> int:
    ws = open_ws(args.ws)
    unit(load(ws), args.unit)
    got = wait(ws, args.unit, args.timeout, args.poll)
    if got is None:
        echo(f"Решения по {args.unit} нет за {args.timeout:g} с — ожидание остановлено.")
        return 3
    echo(f"DECISION {got['unit']} {got['decision']} {got.get('note') or ''}".rstrip())
    return 0


def cmd_set(args) -> int:
    set_status(open_ws(args.ws), args.phase, args.status, args.note)
    return 0


def cmd_event(args) -> int:
    event(open_ws(args.ws), args.text)
    return 0


def cmd_lock(args) -> int:
    set_lock(open_ws(args.ws), None if args.release else args.phase)
    return 0


def register(sub) -> None:
    p = sub.add_parser("status", help="workspace status with plain stage names (alias of 'state show')")
    p.add_argument("ws")
    p.add_argument("--plain", action="store_true", help="machine-readable v0.1 format")
    p.set_defaults(func=cmd_show)
    p = sub.add_parser("state", help="read or update workspace state")
    ss = p.add_subparsers(dest="state_cmd", required=True)
    s = ss.add_parser("show")
    s.add_argument("ws")
    s.add_argument("--plain", action="store_true", help="machine-readable v0.1 format")
    s.set_defaults(func=cmd_show)
    s = ss.add_parser("set")
    s.add_argument("ws")
    s.add_argument("--phase", required=True, help="unit id (F1, M-B5, D3)")
    s.add_argument("--status", required=True, choices=STATUSES)
    s.add_argument("--note")
    s.set_defaults(func=cmd_set)
    s = ss.add_parser("event")
    s.add_argument("ws")
    s.add_argument("text")
    s.set_defaults(func=cmd_event)
    s = ss.add_parser("decide", help="apply a human decision at a checkpoint (advance, repeat, pivot, stop, field-ready)")
    s.add_argument("ws")
    s.add_argument("--unit", required=True)
    s.add_argument("--decision", required=True, choices=DECISIONS)
    s.add_argument("--note")
    s.add_argument("--via", default="cli", choices=["cli", "chat", "serve", "auto"])
    s.add_argument("--return-to", help="phase to return to on pivot (default: registry returns.to)")
    s.set_defaults(func=cmd_decide)
    s = ss.add_parser("wait", help="block until a decision for the unit arrives; exit 3 on timeout")
    s.add_argument("ws")
    s.add_argument("--unit", required=True)
    s.add_argument("--timeout", type=float, default=7200)
    s.add_argument("--poll", type=float, default=1.0)
    s.set_defaults(func=cmd_wait)
    s = ss.add_parser("lock", help="mark a phase as driven by the current session (used by the Stop hook)")
    s.add_argument("ws")
    s.add_argument("--phase")
    s.add_argument("--release", action="store_true")
    s.set_defaults(func=cmd_lock)
