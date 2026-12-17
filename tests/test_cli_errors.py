import pytest


@pytest.mark.parametrize("argv,code", [
    (["check", "/nonexistent/ws"], "WS_NOT_FOUND"),
    (["status", "/nonexistent/ws"], "WS_NOT_FOUND"),
])
def test_missing_workspace(run, argv, code):
    rc, out, err = run(*argv)
    assert rc != 0 and code in err and "Traceback" not in err


def test_empty_workspace_check_is_clean(run, ws):
    rc, out, err = run("check", ws)
    assert rc == 0 and "Traceback" not in err


def test_malformed_jsonl_line(run, ws):
    with (ws / "evidence" / "claims.jsonl").open("a", encoding="utf-8") as fh:
        fh.write("{not json\n")
    rc, out, err = run("claim", "list", ws)
    assert rc != 0 and "MALFORMED_JSONL" in err and "Traceback" not in err


def test_missing_snapshot_file(run, ws, tmp_path):
    page = tmp_path / "p.md"
    page.write_text("Цитата для проверки целостности снимка.", encoding="utf-8")
    run("source", "add", ws, "--url", "https://x.example.org/a", "--title", "t", "--publisher", "p", "--type", "media",
        "--tier", "secondary", "--snapshot-file", page)
    (ws / "evidence" / "snapshots" / "S0001.md").unlink()
    rc, out, err = run("claim", "add", ws, "--phase", "F1", "--statement", "Цитата есть", "--kind", "fact",
                       "--level", "2", "--quote", "S0001::Цитата для проверки")
    assert rc != 0 and "SNAPSHOT_MISSING" in err and "Traceback" not in err
