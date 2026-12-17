"""Stop hook: refuse to end the turn while a session-driven research phase is locked and its last check is red.

Reads the Stop payload on stdin. Allows the stop when stop_hook_active is true (no loops), when
MROS_ALLOW_STOP=1, or when no workspace holds a fresh session lock: a lock older than LOCK_TTL_HOURS was left by a
crashed session and must not hold up unrelated work in the same project. Stdlib only, Python 3.9+.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

LOCK_TTL_HOURS = 6
MROS = Path(__file__).resolve().parents[1] / "scripts" / "mros"


def project_root() -> Path:
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path.cwd())


def is_fresh(since: str | None) -> bool:
    try:
        start = datetime.fromisoformat(str(since).replace("Z", "+00:00"))
    except ValueError:
        return True
    return datetime.now(start.tzinfo) - start < timedelta(hours=LOCK_TTL_HOURS)  # mros writes local time


def blocking_reason(root: Path) -> str | None:
    for state_path in sorted((root / "research").glob("*/state.json")):
        try:
            st = json.loads(state_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        lock = st.get("lock")
        if not lock or not lock.get("session_driven") or not is_fresh(lock.get("since")):
            continue
        phase = lock.get("phase")
        check = st.get("last_check") or {}
        green = check.get("phase") in (phase, None) and check.get("errors") == 0
        if not green:
            ws = state_path.parent.relative_to(root)
            detail = (f"last check: errors={check.get('errors')}" if check else "no check recorded yet")
            return (f"Phase {phase} of {ws} is not finished ({detail}). Continue the research protocol: run "
                    f"`{MROS} check {ws} --phase {phase}` and fix errors, or follow step 8 (set BLOCKED and "
                    f"`{MROS} state lock {ws} --release`) to stop deliberately.")
    return None


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError:
        payload = {}
    if payload.get("stop_hook_active") or os.environ.get("MROS_ALLOW_STOP") == "1":
        return 0
    reason = blocking_reason(project_root())
    if reason:
        sys.stdout.write(json.dumps({"decision": "block", "reason": reason}) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
