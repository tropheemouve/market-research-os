"""Single output channel for the CLI (keeps stray debug prints out of the codebase)."""

from __future__ import annotations

import json
import sys
from typing import Any


def echo(text: str = "") -> None:
    sys.stdout.write(f"{text}\n")


def err(text: str) -> None:
    sys.stderr.write(f"{text}\n")


def echo_json(data: Any) -> None:
    sys.stdout.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


class CliError(Exception):
    """An expected, user-facing failure: printed as one line, mapped to an exit code."""

    def __init__(self, code: str, message: str, exit_code: int = 2):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.exit_code = exit_code
