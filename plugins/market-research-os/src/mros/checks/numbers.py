"""Number provenance: every number in a report must come from a cited claim, a calc result or a gate threshold.

Skipped on purpose (they carry no market fact): years (1990–2100, written without a space and without a currency),
day-of-month in dates, ordinals, plain integers ≤ 20 without a unit, currency or «раз» (counts, numbering),
stage/phase/claim IDs, URLs, code and chart blocks, and numbers whitelisted with `<!-- mros:allow-number 57,8 -->`
(every whitelist is reported as a warning, so a reader sees it).
An explicit minus must match a negative value: «−30 %» is not evidence for +30 %.
Matching tolerance follows the displayed precision: «1,2 млн» matches anything in [1,15 млн; 1,25 млн].
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .. import quantities
from . import Context, refs_in, strip_code

MONTHS = ("января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря|"
          "январь|февраль|март|апрель|май|июнь|июль|август|сентябрь|октябрь|ноябрь|декабрь")
SCALE_RE = (r"тыс(?:\.|яч\w*)?|млн\.?|миллион\w*|млрд\.?|миллиард\w*|трлн\.?|триллион\w*")
NUM_RE = re.compile(
    r"(?<![\w.,/:#№])"
    r"(?P<mult>×\s?)?"
    r"(?P<sign>[−-])?"
    r"(?P<int>\d{1,3}(?:[    ]\d{3})+(?!\d)|\d+)"
    r"(?:[,.](?P<frac>\d+)(?!\d))?"
    rf"(?P<unit>\s?(?:%|п\.\s?п\.|{SCALE_RE})(?![а-яёa-z]))?",
    re.I,
)
SCALES = {"тыс": 1e3, "млн": 1e6, "миллион": 1e6, "млрд": 1e9, "миллиард": 1e9, "трлн": 1e12, "триллион": 1e12}
ID_TOKEN_RE = re.compile(r"\b(?:M-[A-D]\d{1,2}|[DFGHQ]\d{1,2}|[CSKX]\d{4,})\b")
ALLOW_RE = re.compile(r"<!--\s*mros:allow-number\s+(.+?)-->", re.S)
URL_RE = re.compile(r"https?://\S+")
CURRENCY_RE = re.compile(r"\s*(?:₽|руб|р\.|\$|€|£|₺|₸|usd|eur|долл|евро|тенге|лир)", re.I)
TIMES_RE = re.compile(r"\s*раза?\b", re.I)
LINK_RE = re.compile(r"\[([^\]]*)\]\([^)]*\)")


@dataclass
class Num:
    raw: str
    value: float
    decimals: int
    scale: float
    pct: bool
    ratio: bool


def _unit_info(unit: str) -> tuple[float, bool]:
    scale = 1.0
    for key, mult in SCALES.items():
        if unit.startswith(key):
            scale = mult
    return scale, unit.startswith("%") or unit.startswith("п.")


def parse_numbers(text: str) -> list[Num]:
    """Parse Russian-formatted numbers: «1 234,5 млн ₽», «12,5 %», «×2,4», «10–15 %», skipping years/dates.

    In a range «2,9–3,4 млрд» the first number inherits the unit of the second.
    """
    raw = []
    for m in NUM_RE.finditer(text):
        int_part = re.sub(r"[    ]", "", m.group("int"))
        sign = m.group("sign")
        before = text[: m.start()].rstrip()
        if sign and before and before[-1].isdigit():
            sign = None  # «10-15» is a range, not a negative number
        raw.append({"m": m, "int": int_part, "frac": m.group("frac") or "", "sign": sign,
                    "unit": (m.group("unit") or "").strip().lower(), "mult": bool(m.group("mult"))})
    for cur, nxt in zip(raw, raw[1:], strict=False):
        between = text[cur["m"].end(): nxt["m"].start()]
        if not cur["unit"] and nxt["unit"] and re.fullmatch(r"\s*[–—-]\s*", between):
            cur["unit"], cur["inherited"] = nxt["unit"], True
    out: list[Num] = []
    for tok in raw:
        m, int_part, frac, unit = tok["m"], tok["int"], tok["frac"], tok["unit"]
        after = text[m.end(): m.end() + 14]
        bare = not frac and not unit and not tok["mult"]
        measured = bool(CURRENCY_RE.match(after) or TIMES_RE.match(after)) or text[: m.start()].rstrip().endswith(("$", "€", "£"))
        if bare and not measured and m.group("int") == int_part and len(int_part) == 4 and 1990 <= int(int_part) <= 2100:
            continue
        if bare and re.match(rf"\s*(?:{MONTHS})", after, re.I):
            continue
        if re.match(r"-(?:[а-яё]{1,3})\b", after, re.I):
            continue  # ordinal «3-й»
        value = float(f"{int_part}.{frac}" if frac else int_part)
        if bare and not tok["sign"] and not measured and value <= 20:
            continue
        scale, pct = _unit_info(unit)
        value *= scale
        if tok["sign"]:
            value = -value
        out.append(Num(m.group(0).strip(), value, len(frac), scale, pct, tok["mult"]))
    return out


def _numbers_from(obj, acc: list[float]) -> None:
    if isinstance(obj, bool):
        return
    if isinstance(obj, int | float):
        acc.append(float(obj))
    elif isinstance(obj, dict):
        for v in obj.values():
            _numbers_from(v, acc)
    elif isinstance(obj, list):
        for v in obj:
            _numbers_from(v, acc)


def matches(n: Num, candidates: list[float]) -> bool:
    tol = max(abs(n.value) * 0.005, 0.5 * 10 ** (-n.decimals) * n.scale)
    for c in candidates:
        if n.value < 0 < c:
            continue
        for cand in (c, abs(c)):
            if abs(abs(n.value) - cand) <= tol or abs(n.value - cand) <= tol:
                return True
            if n.pct and (abs(abs(n.value) / 100 - cand) <= tol / 100):
                return True
    return False


def _claim_values(ctx: Context, cid: str) -> list[float]:
    c = ctx.claims.get(cid)
    if not c:
        return []
    acc: list[float] = []
    if c["value"] is not None:
        acc.append(float(c["value"]))
    # a fact is backed by its quote; the words of its statement are the agent's own and prove nothing
    texts = [q["text"] for q in c["quotes"]]
    if c["kind"] in ("assumption", "derived"):
        texts.append(c["statement_ru"])
    for text in texts:
        acc += [n.value for n in parse_numbers(text)]
    acc += [v for q in c["quotes"] for v in quantities.numbers(q["text"])]
    if c.get("derived_from") and c["derived_from"]["calc_id"] in ctx.calcs:
        _numbers_from(ctx.calcs[c["derived_from"]["calc_id"]]["result"], acc)
    return acc


def _blocks(text: str) -> list[tuple[int, str]]:
    """Paragraphs, list items and table rows, with their 1-based starting line."""
    blocks, buf, start = [], [], 0
    for i, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        single = stripped.startswith("|") or re.match(r"^([-*+]|\d+[.)])\s", stripped) or stripped.startswith("#")
        if not stripped or single:
            if buf:
                blocks.append((start, " ".join(buf)))
                buf = []
            if single:
                blocks.append((i, stripped))
            continue
        if not buf:
            start = i
        buf.append(stripped)
    if buf:
        blocks.append((start, " ".join(buf)))
    return blocks


def _coverage_lines(body: str, heading: str) -> set[int]:
    lines, inside = set(), False
    for i, line in enumerate(body.splitlines(), 1):
        if line.startswith("## "):
            inside = line.strip().startswith(heading)
            continue
        if inside:
            lines.add(i)
    return lines


def check_text(ctx: Context, unit: str, text: str, location: str) -> None:
    allowed: list[float] = []
    for m in ALLOW_RE.finditer(text):
        ctx.warn("numbers", "NUMBER_WHITELISTED", location, f"«{m.group(1).strip()[:60]}» is allowed without a source")
        allowed += [n.value for n in parse_numbers(m.group(1).replace(";", "  "))]
        allowed += [float(x) for x in re.findall(r"\b\d{1,4}\b", m.group(1))]
    thresholds: list[float] = []
    for rows in ctx.config.get("gates", {}).get("thresholds", {}).values():
        thresholds += [float(t["value"]) for t in rows]
    phase_vals: list[float] = []
    for cid, c in ctx.claims.items():
        if c["status"] == "active" and c["phase"] == unit:
            phase_vals += _claim_values(ctx, cid)
    for calc in ctx.unit_calcs(unit):
        _numbers_from(calc["result"], phase_vals)

    body = strip_code(text)
    coverage = _coverage_lines(body, ctx.structure["coverage_section"])
    for lineno, block in _blocks(body):
        if lineno in coverage and block.startswith("|"):
            continue  # coverage table rows restate registry tasks; they carry no market numbers
        refs = refs_in(block)
        clean = re.sub(r"\[[CSK]\d{4,}(?:\s*[,;]\s*[CSK]\d{4,})*\]", " ", block)
        clean = LINK_RE.sub(r"\1", clean)
        clean = URL_RE.sub(" ", clean)
        clean = ID_TOKEN_RE.sub(" ", clean)
        clean = re.sub(r"^#+\s*[\d.]*\s*", "", clean)
        clean = re.sub(r"^([-*+]|\d+[.)])\s", "", clean)
        nums = parse_numbers(clean)
        if not nums:
            continue
        if refs:
            cands = []
            for r in refs:
                if r.startswith("C"):
                    cands += _claim_values(ctx, r)
                elif r.startswith("K") and r in ctx.calcs:
                    _numbers_from(ctx.calcs[r]["result"], cands)
        else:
            cands = list(phase_vals)
        cands += thresholds + allowed
        for n in nums:
            if not matches(n, cands):
                scope = "cited refs " + ",".join(sorted(set(refs))) if refs else f"claims/calcs of {unit}"
                ctx.error("numbers", "NUMBER_WITHOUT_PROVENANCE", f"{location}:{lineno}",
                          f"«{n.raw}» matches no value in {scope}")


def check(ctx: Context) -> None:
    for unit in ctx.units:
        for name in ("report.md", "gate.md"):
            text = ctx.doc(unit, name)
            if text:
                check_text(ctx, unit, text, f"stages/{unit}/{name}")
