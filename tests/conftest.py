from pathlib import Path

import pytest

from mros import cli, registry

SRC = Path(__file__).resolve().parents[1] / "plugins" / "market-research-os" / "src"


@pytest.fixture(autouse=True)
def _pin_clock_and_kb(monkeypatch, tmp_path):
    monkeypatch.setenv("MROS_TODAY", "2026-11-01")
    monkeypatch.setenv("MROS_KB_DIR", str(tmp_path / "kb-entities"))
    # child processes (python -m mros.cli ...) find the engine the same way pytest does
    monkeypatch.setenv("PYTHONPATH", str(SRC))
    registry.load.cache_clear()


@pytest.fixture
def run(capsys):
    """Run the CLI in-process; returns (exit_code, stdout, stderr)."""

    def _run(*argv):
        code = cli.main([str(a) for a in argv])
        out, err = capsys.readouterr()
        return code, out, err

    return _run


@pytest.fixture
def ws(run, tmp_path):
    code, out, err = run("new", "smoke", "--track", "e2e", "--title", "Smoke", "--root", tmp_path / "research")
    assert code == 0, err
    return tmp_path / "research" / "smoke"
