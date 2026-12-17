"""Russian number, money, date and typography formatting for reports (ru-RU conventions).

Thousands separator NBSP, decimal comma, real minus «−», NBSP before units and ₽, «ёлочки».
"""

from __future__ import annotations

import math
import re
from datetime import date

NBSP = " "
MINUS = "−"
MONTHS_GEN = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября",
              "ноября", "декабря"]
CURRENCY = {"RUB": "₽", "USD": "$", "EUR": "€", "TRY": "₺", "KZT": "₸"}
SCALES = [(1e12, "трлн"), (1e9, "млрд"), (1e6, "млн"), (1e3, "тыс.")]
SHORT_WORDS = ("в", "во", "к", "ко", "с", "со", "о", "об", "у", "и", "а", "но", "на", "по", "за", "до", "от", "из",
               "не", "ни", "без", "для", "при", "про")


def fmt_num(x: float | int | None, decimals: int = 1, strip: bool = True) -> str:
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return "—"
    neg = x < 0
    s = f"{abs(x):,.{decimals}f}"
    if strip and "." in s:
        s = s.rstrip("0").rstrip(".")
    s = s.replace(",", NBSP).replace(".", ",")
    return (MINUS if neg and s.strip("0,") else "") + s


def scale_of(x: float) -> tuple[float, str]:
    for factor, name in SCALES:
        if abs(x) >= factor:
            return factor, name
    return 1.0, ""


def fmt_compact(x: float | None, decimals: int = 1) -> str:
    """1 234 567 → «1,2 млн»; 850 000 → «850 тыс»; 950 → «950»."""
    if x is None:
        return "—"
    factor, name = scale_of(x)
    if not name:
        return fmt_num(x, decimals)
    return f"{fmt_num(x / factor, decimals)}{NBSP}{name}"


def fmt_money(x: float | None, currency: str = "RUB", decimals: int = 1) -> str:
    if x is None:
        return "—"
    sym = CURRENCY.get(currency, currency)
    return f"{fmt_compact(x, decimals)}{NBSP}{sym}"


def fmt_pct(x: float | None, decimals: int = 1) -> str:
    """x is already in percent: 12.5 → «12,5 %»."""
    return "—" if x is None else f"{fmt_num(x, decimals)}{NBSP}%"


def fmt_share(x: float | None, decimals: int = 1) -> str:
    """x is a share: 0.125 → «12,5 %»."""
    return "—" if x is None else fmt_pct(x * 100, decimals)


def fmt_range(lo: float, hi: float, unit: str = "", decimals: int = 1) -> str:
    tail = f"{NBSP}{unit}" if unit else ""
    return f"{fmt_num(lo, decimals)}–{fmt_num(hi, decimals)}{tail}"


def fmt_value(x: float | None, unit: str | None, decimals: int = 1) -> str:
    """Format a value by its unit tag: RUB/USD/EUR → money, share → %, % → %, else compact + unit."""
    if x is None:
        return "—"
    u = (unit or "").strip()
    if u in CURRENCY:
        return fmt_money(x, u, decimals)
    if u == "share":
        return fmt_share(x, decimals)
    if u in ("%", "pct"):
        return fmt_pct(x, decimals)
    if u in ("ratio", "×"):
        return f"×{fmt_num(x, decimals)}"
    base = fmt_compact(x, decimals)
    return f"{base}{NBSP}{u}" if u else base


def fmt_date(value: str | date) -> str:
    d = value if isinstance(value, date) else date.fromisoformat(str(value)[:10])
    return f"{d.day}{NBSP}{MONTHS_GEN[d.month - 1]}{NBSP}{d.year}"


def plural(n: int, one: str, few: str, many: str) -> str:
    """Russian plural form: 1 источник, 2 источника, 5 источников."""
    tail = abs(n) % 100
    if 10 < tail < 20:
        return many
    return {1: one, 2: few, 3: few, 4: few}.get(tail % 10, many)


def quote(text: str) -> str:
    return f"«{text}»"


_SHORT_RE = re.compile(r"(?<![\w-])(" + "|".join(SHORT_WORDS) + r") (?=\S)", re.I)


def typograph(text: str) -> str:
    """NBSP after short prepositions/conjunctions, NBSP between a number and its unit, minus sign for negatives."""
    text = _SHORT_RE.sub(lambda m: m.group(1) + NBSP, text)
    text = re.sub(r"(\d) (%|₽|\$|€|млн|млрд|тыс|трлн|м²|кв\.)", lambda m: m.group(1) + NBSP + m.group(2), text)
    text = re.sub(r"(?<![\w\d])-(\d)", MINUS + r"\1", text)
    return text
