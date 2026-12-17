"""JSON Schema validation for every structured file the pipeline writes."""

from __future__ import annotations

import json
from functools import cache
from typing import Any

import jsonschema

from .console import CliError
from .paths import schemas_dir


@cache
def load_schema(name: str) -> dict:
    path = schemas_dir() / f"{name}.schema.json"
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def errors(obj: Any, name: str) -> list[str]:
    validator = jsonschema.Draft202012Validator(load_schema(name))
    out = []
    for e in sorted(validator.iter_errors(obj), key=lambda e: list(e.path)):
        loc = "/".join(str(p) for p in e.path) or "<root>"
        out.append(f"{loc}: {e.message}")
    return out


def validate(obj: Any, name: str) -> None:
    problems = errors(obj, name)
    if problems:
        raise CliError("SCHEMA_INVALID", f"{name}: " + "; ".join(problems[:3]), exit_code=2)
