"""`mros` command-line entry point. Each module registers its own subcommands."""

from __future__ import annotations

import argparse
import sys

from . import (
    __version__,
    brief,
    calc,
    checks,
    digest,
    doc,
    evals,
    ingest,
    injection,
    kb,
    ledger,
    migrate,
    registry,
    render,
    runlog,
    serve,
    state,
    workspace,
)
from .brand import version_line
from .console import CliError, err

MODULES = [doc, registry, workspace, migrate, state, ledger, injection, kb, brief, digest, runlog, calc, checks, evals,
           render, ingest, serve]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mros", description="market-research-os pipeline CLI · by Mindhalla")
    parser.add_argument("--version", action="version", version=version_line(__version__))
    sub = parser.add_subparsers(dest="command", required=True)
    for module in MODULES:
        module.register(sub)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args) or 0)
    except CliError as exc:
        err(f"{exc.code}: {exc.message}")
        return exc.exit_code


if __name__ == "__main__":
    sys.exit(main())
