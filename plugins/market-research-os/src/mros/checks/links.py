"""Online link check (opt-in with --online). Dead links are warnings: the snapshot still proves the quote."""

from __future__ import annotations

import json
import urllib.error
import urllib.request

from ..clock import now_iso
from . import Context

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Safari/605.1.15"
SKIP_HOSTS = ("example.org", "example.com", "example.gov.ru")


def probe(url: str, timeout: float = 10.0) -> int | None:
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (http(s) only, see caller)
                return resp.status
        except urllib.error.HTTPError as exc:
            if method == "GET" or exc.code not in (403, 405, 501):
                return exc.code
        except (urllib.error.URLError, TimeoutError, OSError):
            if method == "GET":
                return None
    return None


DEAD = {404, 410}


def classify(status: int | None) -> str:
    """ok | dead (404/410: the page is gone) | blocked (other 4xx/5xx: bots refused) | unreachable (no response)."""
    if status is None:
        return "unreachable"
    if status < 400:
        return "ok"
    return "dead" if status in DEAD else "blocked"


def check(ctx: Context) -> None:
    if not ctx.online:
        return
    cache_path = ctx.ws.evidence / "linkcheck.json"
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    for sid, src in ctx.sources.items():
        if not set(src["phases"]) & set(ctx.units) or src["retrieved_via"] in ("human", "synthetic"):
            continue
        url = src["url"]
        if not url.startswith(("http://", "https://")) or any(h in src["domain"] for h in SKIP_HOSTS):
            continue
        status = probe(url)
        kind = classify(status)
        cache[url] = {"status": status, "kind": kind, "checked_at": now_iso()}
        loc = f"evidence/sources.jsonl:{sid}"
        if kind == "dead":
            ctx.warn("links", "DEAD_LINK", loc, f"{url} → {status} (page gone; the snapshot still holds the quote)")
        elif kind == "blocked":
            ctx.warn("links", "BLOCKED_LINK", loc, f"{url} → {status} (anti-bot or rate limit; page exists for people)")
        elif kind == "unreachable":
            ctx.warn("links", "UNREACHABLE_LINK", loc, f"{url} → no response from this network")
    cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
