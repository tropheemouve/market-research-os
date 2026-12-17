import http.client
import json
import re
import shutil
import threading

import pytest

from mros import serve, state
from mros.workspace import open_ws
from test_checks import GOOD


@pytest.fixture
def served(tmp_path):
    ws_path = tmp_path / "good"
    shutil.copytree(GOOD, ws_path)
    ws = open_ws(ws_path)
    from mros.render import artifact

    artifact.write(ws)
    httpd = serve.make_server(ws, 0, log=lambda _msg: None)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield ws, httpd.server_address
    httpd.shutdown()
    httpd.server_close()


def request(addr, method, path, body=None, headers=None):
    conn = http.client.HTTPConnection(*addr, timeout=5)
    conn.request(method, path, body=body, headers=headers or {})
    resp = conn.getresponse()
    data = resp.read()
    conn.close()
    return resp.status, data


def page_token(addr):
    return re.search(rb"MROS_TOKEN='([^']+)'", request(addr, "GET", "/")[1]).group(1).decode()


def post(addr, payload, header=True, **extra):
    headers = {"Content-Type": "application/json", **extra}
    if header:
        headers["X-MROS"] = page_token(addr)
    return request(addr, "POST", "/api/decision", json.dumps(payload, ensure_ascii=False).encode("utf-8"), headers)


def test_binds_localhost_and_serves_the_page(served):
    ws, addr = served
    assert addr[0] == "127.0.0.1"
    code, body = request(addr, "GET", "/")
    html = body.decode("utf-8")
    assert code == 200 and "window.MROS_SERVED=true" in html and "/api/state" in html
    code, body = request(addr, "GET", "/api/state")
    assert code == 200 and json.loads(body)["slug"] == "good"


def test_file_on_disk_has_guarded_code_but_no_flag(served):
    ws, _ = served
    disk = ws.artifact_path.read_text(encoding="utf-8")
    assert "window.MROS_SERVED&&window.mrosDecide" in disk and "MROS_SERVED=true" not in disk
    assert "navigator.clipboard" in disk


@pytest.mark.parametrize("path", ["/../pyproject.toml", "/%2e%2e/%2e%2e/pyproject.toml", "/stages/../../../etc/passwd",
                                  "/nope.html"])
def test_paths_outside_the_workspace_are_404(served, path):
    _, addr = served
    assert request(addr, "GET", path)[0] == 404


def test_decision_requires_header_known_unit_valid_decision_and_small_body(served):
    ws, addr = served
    before = ws.state_path.read_text(encoding="utf-8")
    assert post(addr, {"unit": "F1", "decision": "advance"}, header=False)[0] == 403
    assert post(addr, {"unit": "F9", "decision": "advance"})[0] == 404
    assert post(addr, {"unit": "F1", "decision": "launch"})[0] == 400
    code, _ = request(addr, "POST", "/api/decision", b"x" * 5000,
                      {"X-MROS": page_token(addr), "Content-Length": "5000"})
    assert code == 413
    assert ws.state_path.read_text(encoding="utf-8") == before


def test_valid_decision_updates_state_and_rerenders(served):
    ws, addr = served
    mtime = ws.artifact_path.stat().st_mtime_ns
    code, body = post(addr, {"unit": "F1", "decision": "advance", "note": "идём к людям"})
    assert code == 200 and json.loads(body)["status"] == "DONE"
    rec = json.loads((ws.stage_dir("F1") / "decision.json").read_text(encoding="utf-8"))
    assert rec["decision"] == "advance" and rec["via"] == "serve" and rec["note"] == "идём к людям"
    assert state.unit(state.load(ws), "F1")["status"] == "DONE"
    assert ws.artifact_path.stat().st_mtime_ns > mtime
    assert "Решение: advance" in (ws.stage_dir("F1") / "gate.md").read_text(encoding="utf-8")


def test_busy_port_gives_a_plain_message(served, run):
    ws, addr = served
    code, out, err = run("serve", ws.root, "--port", str(addr[1]))
    assert code != 0 and "PORT_BUSY" in (out + err) and "Traceback" not in (out + err)
