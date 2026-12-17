import json
import shutil
from pathlib import Path

from mros import brand

GOOD = Path(__file__).resolve().parent / "fixtures" / "workspaces" / "good"


def _old_layout(tmp_path: Path) -> Path:
    """Copy the good fixture back into the v0.1 layout (ledger/, phases/, old path prefixes)."""
    ws = tmp_path / "old"
    shutil.copytree(GOOD, ws)
    (ws / "evidence").rename(ws / "ledger")
    (ws / "stages").rename(ws / "phases")
    (ws / "README.md").unlink()
    for name, field, new, old in (("sources.jsonl", "snapshot", "evidence/", "ledger/"),
                                  ("calcs.jsonl", "output_file", "stages/", "phases/")):
        path = ws / "ledger" / name
        recs = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
        for r in recs:
            r[field] = old + r[field][len(new):]
        path.write_text("\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in recs) + "\n",
                        encoding="utf-8")
    return ws


def test_migrate_converts_old_layout_once(run, tmp_path):
    ws = _old_layout(tmp_path)
    code, out, err = run("migrate", ws)
    assert code == 0, err
    assert "ledger/ → evidence/" in out and "phases/ → stages/" in out and "snapshot paths" in out
    assert (ws / "evidence" / "snapshots").is_dir() and (ws / "stages" / "F1" / "report.md").exists()
    assert not (ws / "ledger").exists() and not (ws / "phases").exists()
    assert (ws / "README.md").exists()
    src = json.loads((ws / "evidence" / "sources.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert src["snapshot"].startswith("evidence/snapshots/")
    code, out, _ = run("migrate", ws)
    assert code == 0 and out.strip() == "nothing to migrate"
    code, out, err = run("check", ws, "--phase", "F1")
    assert code == 0, out + err


def test_migrate_dry_run_changes_nothing(run, tmp_path):
    ws = _old_layout(tmp_path)
    code, out, _ = run("migrate", ws, "--dry-run")
    assert code == 0 and "would move ledger/ → evidence/" in out
    assert (ws / "ledger").is_dir() and not (ws / "evidence").exists()


def test_migrate_refuses_conflict(run, tmp_path):
    ws = _old_layout(tmp_path)
    (ws / "evidence").mkdir()
    code, _, err = run("migrate", ws)
    assert code != 0 and "MIGRATE_CONFLICT" in err


def test_new_workspace_has_readme(ws):
    text = (ws / "README.md").read_text(encoding="utf-8")
    assert "index.html" in text and "Mindhalla" in text and "smoke" in text


def test_version_line_is_branded(run, capsys):
    try:
        run("--version")
    except SystemExit:
        pass
    out = capsys.readouterr().out
    assert "by Mindhalla" in out


def test_rendered_pages_carry_the_brand(run, tmp_path):
    ws = tmp_path / "good"
    shutil.copytree(GOOD, ws)
    code, _, err = run("render", ws, "--phase", "F1")
    assert code == 0, err
    html = (ws / "stages" / "F1" / "report.html").read_text(encoding="utf-8")
    assert '<meta name="author" content="Mindhalla">' in html
    assert brand.footer_html() in html and "by Mindhalla" in html
