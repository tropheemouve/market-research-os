"""Personal data in field material: transcripts must carry respondent codes, never phones, e-mails or profile links."""

from __future__ import annotations

import re
from pathlib import Path

from . import Context

PATTERNS = {
    "phone": re.compile(r"(?<!\d)(?:\+7|8)[\s(-]*\d{3}[\s)-]*\d{3}[\s-]*\d{2}[\s-]*\d{2}(?!\d)"
                        r"|(?<!\d)\+\d{1,3}[\s-]?\(?\d{2,4}\)?[\s-]?\d{3}[\s-]?\d{2,4}(?:[\s-]?\d{2})?(?!\d)"),
    "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    "profile": re.compile(r"(?:t\.me/|vk\.com/|instagram\.com/|facebook\.com/|wa\.me/)[\w.]+", re.I),
}


def mask(text: str) -> str:
    return text[:2] + "…" + text[-2:] if len(text) > 6 else "…"


def find(text: str) -> list[tuple[int, str, str]]:
    """(line number, kind, masked match) for every personal-data hit."""
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        for kind, rx in PATTERNS.items():
            hits += [(n, kind, mask(m.group(0))) for m in rx.finditer(line)]
    return hits


def check(ctx: Context) -> None:
    for sub in ("field/inbox", "field/interviews"):
        base: Path = ctx.ws.root / sub
        if not base.is_dir():
            continue
        for path in sorted(base.glob("*")):
            if path.suffix not in (".md", ".txt"):
                continue
            for line, kind, masked in find(path.read_text(encoding="utf-8", errors="replace")):
                ctx.warn("pii", "PII_DETECTED", f"{sub}/{path.name}:{line}",
                         f"{kind} {masked}: replace personal data with the respondent code (R01, P01)")
