"""Does a quote really contain the number a claim carries? Reads Russian, English and Turkish number formats.

A claim's `value` is the figure calculators and reports reuse, so it must be visible in the verbatim quote. Values 0
and 1 are coded indicators («no blocking rule found», «respondent has the problem») and are not looked up.
"""

from __future__ import annotations

import re

_SPACES = "    "
_NUM = re.compile(rf"\d{{1,3}}(?:[{_SPACES},.']\d{{3}})+(?!\d)(?:[.,]\d+)?|\d+(?:[.,]\d+)?")
_SCALES = [(re.compile(rx, re.I), mult) for rx, mult in (
    (r"тыс(?:\.|яч\w*)?|thousand\b|k\b|bin\b", 1e3),
    (r"млн\.?|миллион\w*|million\b|mln\b|mn\b|m\b|milyon\b", 1e6),
    (r"млрд\.?|миллиард\w*|billion\b|bln\b|bn\b|b\b|milyar\b", 1e9),
    (r"трлн\.?|триллион\w*|trillion\b|tn\b|trilyon\b", 1e12),
)]
_WORDS = [(re.compile(rf"(?<![а-яёa-z])(?:{rx})(?![а-яёa-z])", re.I), value) for rx, value in (
    (r"дв(?:а|е|ух|умя|ое)|two", 2), (r"тр(?:и|ёх|ех|емя|ое)|three", 3), (r"четыр(?:е|ёх|ех|ьмя)|four", 4),
    (r"пят(?:ь|и|ью|еро)|five", 5), (r"шест(?:ь|и|ью)|six", 6), (r"сем(?:ь|и|ью)|seven", 7),
    (r"вос(?:емь|ьми|емью)|eight", 8), (r"девят(?:ь|и|ью)|nine", 9), (r"десят(?:ь|и|ью|ка|ок)|ten", 10),
    (r"одиннадцат(?:ь|и)|eleven", 11), (r"двенадцат(?:ь|и)|twelve", 12), (r"пятнадцат(?:ь|и)|fifteen", 15),
    (r"двадцат(?:ь|и)|twenty", 20), (r"половин\w*|half", 0.5), (r"трет(?:ь|и|ью)|third", 1 / 3),
    (r"четверт(?:ь|и|ью)|quarter", 0.25),
)]


def _readings(raw: str) -> set[float]:
    """«1.200» is 1200 in Russian and Turkish but 1.2 in English: keep every reading."""
    s = re.sub(rf"[{_SPACES}']", "", raw)
    out = set()
    for variant in (s.replace(",", "."), s.replace(",", ""), s.replace(".", "").replace(",", ".")):
        try:
            out.add(float(variant))
        except ValueError:
            continue
    return out


def _scale(text: str) -> set[float]:
    head = text.lstrip(_SPACES + "-")[:14]
    return {mult for rx, mult in _SCALES if rx.match(head)}


def numbers(text: str) -> list[float]:
    out: list[float] = []
    for m in _NUM.finditer(text):
        mults = {1.0} | _scale(text[m.end():])
        tail = re.match(rf"\s*[–—-]\s*[\d{_SPACES}.,]+(.{{0,15}})", text[m.end():])
        if tail:  # «2,9–3,4 млрд»: the first number inherits the scale of the second
            mults |= _scale(tail.group(1))
        out += [v * k for v in _readings(m.group(0)) for k in mults]
    return out + [value for rx, value in _WORDS if rx.search(text)]


def supported(value: float, texts: list[str]) -> bool:
    if value in (0, 1):
        return True
    target = abs(float(value))
    for text in texts:
        for n in numbers(text):
            if any(abs(target - x) <= max(x * 0.005, 1e-9) for x in (n, n / 100)):
                return True
    return False
