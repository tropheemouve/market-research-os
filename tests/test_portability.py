import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NEEDLE = "/" + "Users" + "/"  # assembled so this file does not match itself
ALLOWED = ("docs/sources/README.md", "docs/adr/", "inputs/context.md", "evidence/snapshots/")


def tracked_files():
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return [line for line in out.splitlines() if line]


def test_no_absolute_user_paths_in_tracked_files():
    offenders = []
    for rel in tracked_files():
        if rel.startswith(ALLOWED) or any(a in rel for a in ALLOWED):
            continue
        path = ROOT / rel
        if path.suffix in (".pdf", ".png", ".jpg"):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError):
            continue
        if NEEDLE in text:
            offenders.append(rel)
    assert offenders == [], offenders


def test_license_docs_and_methodology_map():
    assert "PolyForm Noncommercial" in (ROOT / "LICENSE").read_text(encoding="utf-8")
    for doc in ("docs/architecture.md", "docs/methodology-map.md", "docs/adr/0002-evidence-model.md",
                "docs/token-budget.md"):
        assert (ROOT / doc).exists(), doc
    mapping = (ROOT / "docs" / "methodology-map.md").read_text(encoding="utf-8")
    assert all(f"| F{i} " in mapping for i in range(9))


def test_standards_audit_table_is_complete():
    import re

    text = (ROOT / "docs" / "standards-audit.md").read_text(encoding="utf-8")
    rows = [r for r in text.splitlines() if r.startswith("| ") and not r.startswith("| Практика")]
    statuses = [r.split("|")[4].strip() for r in rows]
    assert len(rows) >= 25 and set(statuses) <= {"есть", "частично", "нет"}
    for row, status in zip(rows, statuses, strict=True):
        if status != "есть":
            assert re.search(r"план, п\. \d|v0\.2", row), row[:60]
    roadmap = (ROOT / "docs" / "roadmap.md").read_text(encoding="utf-8")
    for n in set(re.findall(r"план, п\. (\d)", text)):
        assert re.search(rf"^{n}\. \*\*", roadmap, re.M), n
