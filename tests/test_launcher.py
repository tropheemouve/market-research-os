"""The launcher must work from any directory and never write into the (read-only) plugin folder."""

import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "market-research-os"
LAUNCHER = PLUGIN / "scripts" / "mros"


def plugin_state():
    out = subprocess.run(["git", "status", "--porcelain", "--ignored", "--", str(PLUGIN)], cwd=ROOT,
                         capture_output=True, text=True, check=True).stdout
    return sorted(line for line in out.splitlines() if "__pycache__" not in line)


def test_launcher_from_foreign_directory_leaves_plugin_untouched(tmp_path):
    env = dict(os.environ, MROS_TODAY="2026-11-01", MROS_CACHE=str(tmp_path / "cache"), MROS_KB_DIR=str(tmp_path / "kb"))
    for var in ("MROS_HOME", "MROS_PROJECT"):
        env.pop(var, None)
    work = tmp_path / "project"
    work.mkdir()
    before = plugin_state()

    new = subprocess.run([str(LAUNCHER), "new", "bike-repair", "--track", "e2e", "--title", "Bike repair"],
                         cwd=work, env=env, capture_output=True, text=True, timeout=300)
    assert new.returncode == 0, new.stdout + new.stderr
    assert (work / "research" / "bike-repair" / "state.json").is_file()

    status = subprocess.run([str(LAUNCHER), "status", "research/bike-repair"], cwd=work, env=env,
                            capture_output=True, text=True, timeout=300)
    assert status.returncode == 0, status.stdout + status.stderr
    assert "bike-repair" in status.stdout or "F0" in status.stdout

    assert plugin_state() == before
