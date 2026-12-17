"""`mros doc`: print a methodology file of the plugin.

The plugin lives outside the user's project, where `cat` and `ls` need a permission each time. This prints protocol,
templates, registry and skill references through the one command the user has already allowed.
"""

from __future__ import annotations

from .console import CliError, echo
from .paths import plugin_root

SHOWN = ("methodology", "skills", "agents", "commands")
TEXT = (".md", ".yaml", ".json")


def cmd_doc(args) -> int:
    root = plugin_root().resolve()
    target = (root / (args.path or "methodology")).resolve()
    if not target.is_relative_to(root) or target.relative_to(root).parts[:1] not in {(d,) for d in SHOWN}:
        raise CliError("NOT_A_DOC", f"only files under {', '.join(SHOWN)} can be shown", exit_code=2)
    if target.is_dir():
        for path in sorted(p for p in target.rglob("*") if p.suffix in TEXT):
            echo(str(path.relative_to(root)))
        return 0
    if not target.is_file() or target.suffix not in TEXT:
        raise CliError("NOT_FOUND", f"no such file: {args.path} (mros doc lists them)", exit_code=2)
    echo(target.read_text(encoding="utf-8").rstrip())
    return 0


def register(sub) -> None:
    p = sub.add_parser("doc", help="print a methodology file of the plugin, or list them")
    p.add_argument("path", nargs="?", help="for example methodology/templates/kits/research-charter.md")
    p.set_defaults(func=cmd_doc)
