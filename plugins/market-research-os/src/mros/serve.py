"""`mros serve`: a local page server for the research artifact, so its buttons can record decisions.

Binds 127.0.0.1 only and answers only requests addressed to 127.0.0.1 or localhost (so a hostile site cannot reach it
through DNS rebinding); a decision also needs the one-time token that is written into the served page. GET serves files inside the workspace (index.html at `/`, with `window.MROS_SERVED=true`),
GET /api/state returns state.json, POST /api/decision applies a checkpoint decision through `state.decide` and
rebuilds index.html. Decisions are files, so the page, the chat and the CLI never disagree.
"""

from __future__ import annotations

import errno
import json
import posixpath
import secrets
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from . import state
from .console import CliError, echo
from .workspace import Workspace, open_ws

MAX_BODY = 4096
LOCAL_HOSTS = ("127.0.0.1", "localhost")
TYPES = {".html": "text/html; charset=utf-8", ".json": "application/json; charset=utf-8", ".md": "text/plain; "
         "charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".png": "image/png", ".svg": "image/svg+xml", ".txt": "text/plain; charset=utf-8"}
SERVED_JS = """<script>window.MROS_SERVED=true;window.MROS_TOKEN='__TOKEN__';
window.mrosDecide=function(box,decision,note,toast){
  toast.textContent='Записываю решение…';
  fetch('/api/decision',{method:'POST',headers:{'Content-Type':'application/json','X-MROS':window.MROS_TOKEN},
    body:JSON.stringify({unit:box.getAttribute('data-unit'),decision:decision,note:note})})
  .then(function(r){return r.json().then(function(j){return [r.ok,j]})})
  .then(function(x){if(x[0]){toast.textContent='Решение записано — файл обновится';
      try{sessionStorage.setItem('mros-updated','1')}catch(e){};setTimeout(function(){location.reload()},900)}
    else{toast.textContent='Не получилось: '+(x[1].error||'ошибка')}})
  .catch(function(){toast.textContent='Сервер недоступен. Скопируйте команду ниже и вставьте в Claude Code.'})};
(function(){var last=null;function poll(){fetch('/api/state',{cache:'no-store'}).then(function(r){return r.json()})
  .then(function(s){if(last===null){last=s.last_update}else if(s.last_update!==last){
    try{sessionStorage.setItem('mros-updated','1')}catch(e){};location.reload()}}).catch(function(){})}
  poll();setInterval(poll,3000)})();
</script>"""


def resolve(root: Path, raw_path: str) -> Path | None:
    """Map a URL path to a file strictly inside the workspace root; None for anything outside or missing."""
    path = unquote(urlsplit(raw_path).path)
    if "\x00" in path:
        return None
    clean = posixpath.normpath("/" + path.lstrip("/"))
    if clean in ("/", "/."):
        clean = "/index.html"
    target = (root / clean.lstrip("/")).resolve()
    try:
        target.relative_to(root)
    except ValueError:
        return None
    return target if target.is_file() else None


def make_handler(ws: Workspace, log=echo):
    root = ws.root.resolve()
    token = secrets.token_urlsafe(24)
    served_js = SERVED_JS.replace("__TOKEN__", token).encode("utf-8")

    class Handler(BaseHTTPRequestHandler):
        server_version = "mros-serve"
        mros_token = token

        def _foreign(self) -> bool:
            host = urlsplit("//" + (self.headers.get("Host") or "")).hostname
            origin = self.headers.get("Origin")
            return host not in LOCAL_HOSTS or bool(origin and urlsplit(origin).hostname not in LOCAL_HOSTS)

        def log_message(self, fmt, *args):  # one line per request through the console
            code = str(args[1]) if len(args) > 1 else ""
            if self.path == "/api/state" and code == "200":
                return  # the page polls every 3 s; a log line per poll is noise
            log(f"serve {self.command} {self.path} → {code}")

        def _send(self, code: int, body: bytes, ctype: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, code: int, data: dict) -> None:
            self._send(code, json.dumps(data, ensure_ascii=False).encode("utf-8"), TYPES[".json"])

        def do_GET(self):  # noqa: N802 (http.server API)
            if self._foreign():
                return self._json(403, {"error": "запрос не с этого компьютера"})
            if urlsplit(self.path).path == "/api/state":
                return self._json(200, state.load(ws))
            target = resolve(root, self.path)
            if target is None:
                return self._json(404, {"error": "не найдено"})
            body = target.read_bytes()
            if target == root / "index.html":
                body = body.replace(b"</head>", served_js + b"\n</head>", 1)
            self._send(200, body, TYPES.get(target.suffix, "application/octet-stream"))

        def do_POST(self):  # noqa: N802
            if urlsplit(self.path).path != "/api/decision":
                return self._json(404, {"error": "не найдено"})
            if self._foreign() or not secrets.compare_digest(self.headers.get("X-MROS") or "", token):
                return self._json(403, {"error": "решение принимает только открытая страница отчёта: обновите её"})
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = MAX_BODY + 1
            if not 0 <= length <= MAX_BODY:
                return self._json(413, {"error": "слишком большой запрос"})
            try:
                data = json.loads(self.rfile.read(length) or b"{}")
                unit_id, decision = str(data["unit"]), str(data["decision"])
                note = str(data.get("note") or "")[:300] or None
            except (ValueError, KeyError, TypeError):
                return self._json(400, {"error": "ожидается JSON с полями unit и decision"})
            try:
                state.unit(state.load(ws), unit_id)
            except CliError:
                return self._json(404, {"error": f"нет этапа {unit_id}"})
            try:
                st = state.decide(ws, unit_id, decision, note, via="serve")
            except CliError as exc:
                return self._json(400, {"error": exc.message})
            from .render import artifact

            artifact.write(ws)
            return self._json(200, {"ok": True, "status": state.unit(st, unit_id)["status"]})

    return Handler


def make_server(ws: Workspace, port: int = 8765, log=echo) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), make_handler(ws, log))


def cmd_serve(args) -> int:
    ws = open_ws(args.ws)
    from .render import artifact

    artifact.write(ws)  # the state may have moved since the page was last rendered
    try:
        httpd = make_server(ws, args.port)
    except OSError as exc:
        if exc.errno == errno.EADDRINUSE:
            raise CliError("PORT_BUSY", f"порт {args.port} уже занят — скорее всего, сервер уже запущен: откройте "
                                        f"http://127.0.0.1:{args.port}/ или выберите другой порт: --port 8766") from None
        raise
    url = f"http://127.0.0.1:{httpd.server_address[1]}/"
    echo(f"Отчёт: {url} · кнопки на странице записывают решения · Ctrl+C — остановить")
    if args.open:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        echo("остановлено")
    finally:
        httpd.server_close()
    return 0


def register(sub) -> None:
    p = sub.add_parser("serve", help="serve research/<slug>/index.html locally so its buttons record decisions")
    p.add_argument("ws")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--open", action="store_true", help="open the page in the default browser")
    p.set_defaults(func=cmd_serve)
