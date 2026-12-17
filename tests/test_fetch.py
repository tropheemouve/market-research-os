from mros import ledger
from mros.fetch import html_to_text, windows

PAGE = """<html><head><meta charset="utf-8"><style>.x{}</style><script>var a=1</script></head><body>
<h1>Продажи велосипедов</h1><p>В 2025 году продано 108 тыс. велосипедов.</p><div>Электровелосипеды —
52 тыс. шт.</div>""" + "<p>Прочий текст страницы.</p>" * 20 + "</body></html>"


def test_html_to_text_strips_scripts_and_keeps_words():
    text = html_to_text(PAGE)
    assert "var a" not in text and ".x{}" not in text
    assert "продано 108 тыс. велосипедов" in text


def test_windows_are_verbatim():
    text = html_to_text(PAGE)
    w = windows(text, r"Электровелосипеды", radius=40)
    assert "Электровелосипеды —" in w and w in text


def test_source_add_fetch_stores_page_text(run, ws, tmp_path, monkeypatch):
    monkeypatch.setenv("MROS_ALLOW_FILE_URLS", "1")
    page = tmp_path / "p.html"
    page.write_text(PAGE, encoding="utf-8")
    code, out, err = run("source", "add", ws, "--url", page.as_uri(), "--title", "t", "--publisher", "p",
                         "--type", "official_stat", "--tier", "primary", "--fetch", "--grep", "продано")
    assert code == 0, err
    w = ledger.open_ws(ws)
    src = ledger.sources(w)[out.split()[0]]
    assert src["retrieved_via"] == "curl"
    assert ledger.quote_in_snapshot(w, src, "продано 108 тыс. велосипедов")


def test_broad_pattern_never_yields_an_empty_snapshot():
    text = " ".join(f"цена {i} рублей за услугу" for i in range(2000))  # every word pair matches → one huge window
    w = windows(text, r"цена|рублей", limit=6000)
    assert 0 < len(w) <= 6000 and w in text  # verbatim prefix of the page, not empty
