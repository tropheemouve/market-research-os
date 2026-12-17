"""Fetch a page and extract its visible text, so snapshots hold the page's own words (not a model's summary).

Stdlib only. Handles charset from headers/meta (utf-8, windows-1251), strips scripts/styles, keeps block breaks.
`windows()` keeps only keyword windows to cap snapshot size while staying verbatim.
"""

from __future__ import annotations

import html
import ipaddress
import os
import re
import socket
import urllib.error
import urllib.parse
import urllib.request
import zlib
from html.parser import HTMLParser

from .console import CliError

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 "
      "Safari/605.1.15")
BLOCK = {"p", "div", "br", "li", "tr", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article",
         "table", "ul", "ol", "header", "footer", "blockquote", "dd", "dt"}
SKIP = {"script", "style", "noscript", "svg", "template", "iframe"}


class _Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.skip += 1
        elif tag in BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in SKIP and self.skip:
            self.skip -= 1
        elif tag in BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def html_to_text(raw: str) -> str:
    p = _Text()
    p.feed(raw)
    text = html.unescape("".join(p.parts))
    text = re.sub(r"[ \t ]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text.strip()


def _decode(body: bytes, content_type: str) -> str:
    m = re.search(r"charset=([\w-]+)", content_type or "", re.I)
    head = body[:4000].decode("ascii", errors="ignore")
    meta = re.search(r"<meta[^>]+charset=[\"']?([\w-]+)", head, re.I)
    for enc in [x for x in ((m and m.group(1)), (meta and meta.group(1)), "utf-8", "windows-1251") if x]:
        try:
            return body.decode(enc)
        except (LookupError, UnicodeDecodeError):
            continue
    return body.decode("utf-8", errors="replace")


def iri_to_uri(url: str) -> str:
    """Percent-encode non-ASCII paths/queries and IDNA-encode hosts (Cyrillic URLs)."""
    p = urllib.parse.urlsplit(url)
    host = p.hostname.encode("idna").decode("ascii") if p.hostname else ""
    netloc = host + (f":{p.port}" if p.port else "")
    return urllib.parse.urlunsplit((p.scheme, netloc or p.netloc, urllib.parse.quote(p.path, safe="/%:@"),
                                    urllib.parse.quote(p.query, safe="=&%+"), ""))


MAX_BYTES = 10 * 1024 * 1024
# VPN clients with "fake IP" DNS answer every name from this range, so it must count as public
FAKE_IP = ipaddress.ip_network("198.18.0.0/15")


def check_public(url: str) -> None:
    """Pages come from the open web only: a hostile page must not make us read local files or internal services."""
    if url.startswith("file://") and os.environ.get("MROS_ALLOW_FILE_URLS") == "1":
        return  # tests and offline fixtures
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise CliError("FETCH_FAILED", f"only http(s) pages can be fetched: {url}")
    try:
        infos = socket.getaddrinfo(parts.hostname.encode("idna").decode("ascii"), None)
    except (OSError, UnicodeError):
        return  # unknown name: the request itself reports it (or a proxy resolves it)
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if not ip.is_global and ip not in FAKE_IP:
            raise CliError("FETCH_FAILED", f"{parts.hostname} is a local or private address")


class _PublicRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_public(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _read_limited(resp) -> bytes:
    body = resp.read(MAX_BYTES + 1)
    if resp.headers.get("Content-Encoding") == "gzip":
        body = zlib.decompressobj(31).decompress(body, MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise CliError("FETCH_FAILED", f"page is larger than {MAX_BYTES // 1024 // 1024} MB")
    return body


def fetch_text(url: str, timeout: float = 25.0) -> str:
    check_public(url)
    target = url if url.startswith("file://") else iri_to_uri(url)
    req = urllib.request.Request(target, headers={"User-Agent": UA, "Accept-Language": "ru,en;q=0.8",
                                                  "Accept-Encoding": "gzip"})
    opener = urllib.request.build_opener(_PublicRedirects)
    try:
        with opener.open(req, timeout=timeout) as resp:
            body = _read_limited(resp)
            ctype = resp.headers.get("Content-Type", "")
    except (urllib.error.URLError, TimeoutError, OSError, zlib.error) as exc:
        raise CliError("FETCH_FAILED", f"{url}: {exc}") from exc
    if "pdf" in ctype.lower() or url.lower().endswith(".pdf"):
        raise CliError("FETCH_FAILED", f"{url}: PDF — extract the relevant text another way (WebFetch) and use --via webfetch")
    text = html_to_text(_decode(body, ctype)) if ("html" in ctype.lower() or b"<html" in body[:2000].lower()) \
        else _decode(body, ctype)
    if len(text) < 200:
        raise CliError("FETCH_FAILED", f"{url}: only {len(text)} chars of text (JS-rendered or blocked page)")
    return text


def windows(text: str, pattern: str, radius: int = 700, limit: int = 6000) -> str:
    """Verbatim keyword windows joined by a marker; raises if nothing matches."""
    rx = re.compile(pattern, re.I)
    spans = []
    for m in rx.finditer(text):
        a, b = max(0, m.start() - radius), min(len(text), m.end() + radius)
        if spans and a <= spans[-1][1]:
            spans[-1] = (spans[-1][0], b)
        else:
            spans.append((a, b))
    if not spans:
        raise CliError("GREP_NO_MATCH", f"pattern {pattern!r} not found in the page text")
    out, total = [], 0
    for a, b in spans:
        chunk = text[a:b].strip()
        room = limit - total
        if len(chunk) > room:
            # a broad pattern merges many matches into one long window: keep its verbatim start instead of
            # dropping it (dropping the first window used to leave an empty snapshot)
            if room >= 200 or not out:
                out.append(chunk[:room].rstrip())
            break
        out.append(chunk)
        total += len(chunk)
    return "\n[…]\n".join(out)
