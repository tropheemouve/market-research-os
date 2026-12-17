import re
import shutil
from pathlib import Path

from mros import cli
from mros.render import build_gallery

GOOD = Path(__file__).parent / "fixtures" / "workspaces" / "good"


def render_good(tmp_path, capsys):
    ws = tmp_path / "good"
    shutil.copytree(GOOD, ws)
    code = cli.main(["render", str(ws), "--phase", "F1"])
    capsys.readouterr()
    return code, (ws / "stages" / "F1" / "report.html").read_text(encoding="utf-8")


def test_report_is_self_contained(tmp_path, capsys):
    code, html = render_good(tmp_path, capsys)
    assert code == 0
    assert "<script" not in html
    assert 'src="http' not in html
    assert '<html lang="ru">' in html


def test_chart_cards_have_conclusion_titles_and_sources(tmp_path, capsys):
    _, html = render_good(tmp_path, capsys)
    cards = re.findall(r'<figure class="chart-card">(.*?)</figure>', html, re.S)
    assert len(cards) == 2
    for card in cards:
        title = re.search(r'<p class="chart-title">(.*?)</p>', card).group(1)
        assert len(title.split()) >= 3
        assert re.search(r'<p class="chart-source">Источник', card)
        assert "Таблица данных" in card


def test_refs_link_to_appendix(tmp_path, capsys):
    _, html = render_good(tmp_path, capsys)
    assert 'href="#c0001"' in html and 'id="c0001"' in html
    assert 'id="s0001"' in html and 'id="k0001"' in html
    assert "[C0001]" not in html


def test_no_bad_tokens_in_report(tmp_path, capsys):
    _, html = render_good(tmp_path, capsys)
    assert not re.search(r"\b(NaN|None|undefined|Infinity)\b", html)


def test_gallery_has_all_types_twice():
    html = build_gallery()
    assert html.count('<figure class="chart-card">') >= 30
    assert "<script" not in html
