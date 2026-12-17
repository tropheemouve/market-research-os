import re
from pathlib import Path

from mros import registry
from mros.render import guide

ROOT = Path(__file__).resolve().parents[1]
COMMANDS = ["research-status", "research-run", "research-gate", "research-new"]


def test_render_guide_writes_md_html_and_map(run, tmp_path, monkeypatch):
    written = guide.write_all(tmp_path)
    assert [p.name for p in written] == ["how-it-works.md", "how-it-works.html", "methodology-map.md"]
    md = (tmp_path / "how-it-works.md").read_text(encoding="utf-8")
    heads = re.findall(r"^## (.+)$", md, re.M)
    assert heads == [registry.public_name(f"F{i}") for i in range(9)]
    for section in md.split("\n## ")[1:]:
        for label in ("**Зачем.**", "**Что получите.**", "**Практики.**", "**Что делаете вы.**", "Контрольная точка"):
            assert label in section, (section[:40], label)
    html = (tmp_path / "how-it-works.html").read_text(encoding="utf-8")
    assert html.count('class="stage"') == 9 and html.count("data-gate=") == 9
    assert "by Mindhalla" in html and "<script" not in html
    mp = (tmp_path / "methodology-map.md").read_text(encoding="utf-8")
    assert all(f"| F{i} | {registry.public_name(f'F{i}')} |" in mp for i in range(9))


def test_committed_docs_are_up_to_date(tmp_path):
    guide.write_all(tmp_path)
    for name in ("how-it-works.md", "how-it-works.html", "methodology-map.md"):
        assert (ROOT / "docs" / name).read_text(encoding="utf-8") == (tmp_path / name).read_text(encoding="utf-8"), \
            f"docs/{name} is stale: run `uv run mros render guide`"


def test_commands_name_stages_publicly():
    count = 0
    for name in COMMANDS:
        for line in (ROOT / "plugins" / "market-research-os" / "commands" / f"{name}.md").read_text(encoding="utf-8").splitlines():
            if re.search("[А-Яа-яЁё]", line) and re.search(r"\b[FG][0-8]\b", line):
                count += 1
                assert re.search(r"\([FG][0-8]\)", line), f"{name}: {line[:80]}"
    assert count >= 4


def test_status_marks_waiting_units(run, ws):
    run("state", "set", ws, "--phase", "F0", "--status", "DONE")
    run("state", "set", ws, "--phase", "F1", "--status", "GATE_PENDING")
    code, out, _ = run("status", ws)
    assert code == 0
    assert "Ставим вопрос" in out and "✓ готово" in out
    assert "⏳ ждёт вас: решение на контрольной точке 1" in out
    assert "Нужно ваше участие: Изучаем рынок по открытым источникам (F1)" in out
