import json

import pytest

from mros import kb, ledger
from mros.console import CliError


def entity(fetched="2026-10-01", ttl=60):
    return {
        "type": "competitor", "slug": "acme-bikes", "name": "Acme Bikes", "aliases": ["Акме"],
        "fetched_date": fetched, "ttl_days": ttl,
        "sources": [{"url": "https://acme.example.org/prices", "title": "Прайс Acme", "publisher": "Acme"}],
        "facts": [{"statement_ru": "Обслуживание стоит 1 900 ₽ за визит", "source_url": "https://acme.example.org/prices",
                   "quote": "Базовое обслуживание велосипеда — от 1 900 ₽ за визит", "date": "2026-10-01"}],
        "confidence": "medium", "caveat": None,
    }


def test_put_get_search(run, tmp_path):
    path = tmp_path / "e.json"
    path.write_text(json.dumps(entity(), ensure_ascii=False), encoding="utf-8")
    assert run("kb", "put", path)[0] == 0
    code, out, _ = run("kb", "get", "competitor", "acme-bikes")
    assert code == 0 and "STALE" not in out and "Acme Bikes" in out
    code, out, _ = run("kb", "search", "акме")
    assert "competitor/acme-bikes" in out


def test_stale_entity_is_marked(run):
    kb.put(entity(fetched="2026-01-01", ttl=60))
    code, out, _ = run("kb", "get", "competitor", "acme-bikes")
    assert code == 0
    assert out.splitlines()[0].startswith("STALE")


def test_invalid_entity_rejected():
    bad = entity()
    del bad["facts"][0]["quote"]
    with pytest.raises(CliError):
        kb.put(bad)


def test_import_creates_verifiable_sources(run, ws):
    kb.put(entity())
    code, out, err = run("kb", "import", ws, "competitor", "acme-bikes", "--phase", "F1")
    assert code == 0, err
    sid = out.strip()
    w = ledger.open_ws(ws)
    src = ledger.sources(w)[sid]
    assert src["retrieved_via"] == "kb" and src["url"] == "https://acme.example.org/prices"
    assert ledger.quote_in_snapshot(w, src, "Базовое обслуживание велосипеда — от 1 900 ₽ за визит")


def test_import_refuses_stale(run, ws):
    kb.put(entity(fetched="2025-01-01", ttl=30))
    code, _, err = run("kb", "import", ws, "competitor", "acme-bikes")
    assert code != 0 and "KB_STALE" in err
