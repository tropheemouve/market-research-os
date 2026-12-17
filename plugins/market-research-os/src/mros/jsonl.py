"""Append-only JSONL ledgers. Later records with the same key fold over earlier ones."""

from __future__ import annotations

import fcntl
import json
import os
import tempfile
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from .console import CliError


class _Held(threading.local):
    def __init__(self):
        self.keys: set[str] = set()


_held = _Held()


def iter_records(path: Path) -> Iterator[tuple[int, dict]]:
    if not path.exists():
        return
    with path.open(encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, 1):
            if not line.strip():
                continue
            try:
                yield lineno, json.loads(line)
            except json.JSONDecodeError as exc:
                raise CliError("MALFORMED_JSONL", f"{path}:{lineno}: {exc.msg}") from exc


def fold(path: Path, key: str) -> dict[str, dict]:
    """Return the latest record per key, preserving first-seen order."""
    out: dict[str, dict] = {}
    for _, rec in iter_records(path):
        out[rec[key]] = rec
    return out


def append(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def write_atomic(path: Path, text: str) -> None:
    """Readers see the old file or the new one, never half of it; a crash leaves the old one."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def next_id(existing: dict[str, dict], prefix: str) -> str:
    nums = [int(k[len(prefix):]) for k in existing if k.startswith(prefix) and k[len(prefix):].isdigit()]
    return f"{prefix}{(max(nums) + 1 if nums else 1):04d}"


@contextmanager
def locked(directory: Path):
    """Exclusive lock for read-next-id-append sequences: parallel agents never get the same id."""
    directory.mkdir(parents=True, exist_ok=True)
    key = str(directory.resolve())
    if key in _held.keys:  # the same thread already holds it: nested calls share one lock
        yield
        return
    with (directory / ".lock").open("w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        _held.keys.add(key)
        try:
            yield
        finally:
            _held.keys.discard(key)
            fcntl.flock(fh, fcntl.LOCK_UN)
