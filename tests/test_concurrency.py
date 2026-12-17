import json
import subprocess
import sys
from pathlib import Path

SCRIPT = """
import sys
from mros import ledger
ws = ledger.open_ws(sys.argv[1])
for i in range(15):
    ledger.add_source(ws, url=f"https://p{sys.argv[2]}.example.org/{i}", title="t", publisher="p",
                      source_type="media", tier="secondary", snapshot=f"page {sys.argv[2]} {i} text")
"""


def test_parallel_writers_get_unique_ids(run, tmp_path):
    run("new", "c", "--track", "e2e", "--title", "C", "--root", tmp_path)
    ws = tmp_path / "c"
    procs = [subprocess.Popen([sys.executable, "-c", SCRIPT, str(ws), str(k)]) for k in range(4)]
    assert all(p.wait(timeout=120) == 0 for p in procs)
    ids = [json.loads(x)["id"] for x in (ws / "evidence" / "sources.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(ids) == 60 and len(set(ids)) == 60
    assert len(list(Path(ws / "evidence" / "snapshots").glob("S*.md"))) == 60
