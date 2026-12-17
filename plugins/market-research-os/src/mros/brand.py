"""Brand line shown by the CLI and every generated page: market-research-os by Mindhalla."""

from __future__ import annotations

from html import escape

NAME = "Mindhalla"
URL = ""
PRODUCT = "market-research-os"
LINE = "by Mindhalla"


def version_line(version: str) -> str:
    return f"mros {version} · {PRODUCT} {LINE}"


def meta_html() -> str:
    return (f'<meta name="author" content="{NAME}">'
            f'<meta name="generator" content="{PRODUCT} {LINE}">')


def footer_html() -> str:
    name = f'<a href="{escape(URL)}">{NAME}</a>' if URL else NAME
    return f'<footer class="brand">{PRODUCT} · by {name}</footer>'
