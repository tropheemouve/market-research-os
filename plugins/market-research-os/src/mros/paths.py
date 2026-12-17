"""Two roots, never mixed: the plugin (read-only methodology) and the user's project (research, knowledge)."""

from __future__ import annotations

import os
from pathlib import Path


def plugin_root() -> Path:
    """Where the engine is installed. An update replaces this folder, so nothing is ever written here."""
    override = os.environ.get("MROS_HOME")
    if override:
        return Path(override).resolve()
    return Path(__file__).resolve().parents[2]


def project_root() -> Path:
    """Where research/ and knowledge/ live: the folder Claude works in.

    From inside a workspace it is the folder that holds research/; from a subfolder of a git repository, its root when
    research/ is there. Never look further up: an unrelated research/ in a parent folder is somebody else's."""
    override = os.environ.get("MROS_PROJECT")
    if override:
        return Path(override).resolve()
    cwd = Path.cwd()
    for folder in (cwd, *cwd.parents):
        if folder.parent.name == "research" and (folder / "state.json").exists():
            return folder.parent.parent
        if (folder / ".git").exists():
            return folder if (folder / "research").is_dir() else cwd
    return cwd


def registry_dir() -> Path:
    return plugin_root() / "methodology" / "registry"


def schemas_dir() -> Path:
    return plugin_root() / "methodology" / "schemas"


def templates_dir() -> Path:
    return plugin_root() / "methodology" / "templates"
