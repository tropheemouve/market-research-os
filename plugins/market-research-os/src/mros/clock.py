"""Time source. MROS_TODAY / MROS_NOW pin dates for deterministic demos and tests."""

from __future__ import annotations

import os
from datetime import date, datetime


def today() -> date:
    pinned = os.environ.get("MROS_TODAY")
    return date.fromisoformat(pinned) if pinned else date.today()


def now_iso() -> str:
    pinned = os.environ.get("MROS_NOW")
    if pinned:
        return pinned
    if os.environ.get("MROS_TODAY"):
        return f"{os.environ['MROS_TODAY']}T00:00:00"
    return datetime.now().replace(microsecond=0).isoformat()
