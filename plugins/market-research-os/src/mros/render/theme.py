"""Colour tokens for reports and charts.

Values are the `dataviz` skill's validated reference palette (categorical order, sequential blue ramp,
blue↔red diverging pair with a gray midpoint, chart chrome). Validated with its validate_palette.js:
light & dark adjacent pairs PASS; first three slots PASS all-pairs (scatter cap = 3 coloured series).
Light slots 3–5 are below 3:1 on the light surface → every chart ships direct labels and a table view.
"""

from __future__ import annotations

CATEGORICAL_LIGHT = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
CATEGORICAL_DARK = ["#3987e5", "#d95926", "#199e70", "#c98500", "#d55181", "#008300", "#9085e9", "#e66767"]
SEQ_BLUE = {100: "#cde2fb", 150: "#b7d3f6", 200: "#9ec5f4", 250: "#86b6ef", 300: "#6da7ec", 350: "#5598e7",
            400: "#3987e5", 450: "#2a78d6", 500: "#256abf", 550: "#1c5cab", 600: "#184f95", 650: "#104281",
            700: "#0d366b"}
SEQ_RED = {250: "#f3a9a8", 350: "#ec7f7e", 450: "#e34948", 550: "#c43a39", 650: "#9e2d2c"}
MAX_LINE_SERIES = 6
MAX_SCATTER_SERIES = 3

LIGHT = {
    "page": "#f9f9f7", "surface": "#fcfcfb", "ink-1": "#0b0b0b", "ink-2": "#52514e", "ink-3": "#6f6e69",
    "grid": "#e1e0d9", "axis": "#c3c2b7", "border": "rgba(11,11,11,0.10)", "neutral": "#f0efec",
    "muted-mark": "#b9b8b0", "accent": CATEGORICAL_LIGHT[0], "good": "#0ca30c", "warning": "#fab219",
    "serious": "#ec835a", "critical": "#d03b3b", "good-text": "#006300",
    "seq-1": SEQ_BLUE[250], "seq-2": SEQ_BLUE[400], "seq-3": SEQ_BLUE[550], "seq-4": SEQ_BLUE[700],
    "seq-track": SEQ_BLUE[100], "neg-1": SEQ_RED[250], "neg-2": SEQ_RED[450], "neg-3": SEQ_RED[650],
    # label ink inside a filled cell: near-black on light fills, white on dark fills (per fill luminance)
    "on-seq-1": "#0b0b0b", "on-seq-2": "#ffffff", "on-seq-3": "#ffffff", "on-seq-4": "#ffffff",
    "on-neg-1": "#0b0b0b", "on-neg-2": "#ffffff", "on-neg-3": "#ffffff",
}
DARK = {
    "page": "#0d0d0d", "surface": "#1a1a19", "ink-1": "#f0efec", "ink-2": "#c3c2b7", "ink-3": "#a3a29b",
    "grid": "#2c2c2a", "axis": "#383835", "border": "rgba(255,255,255,0.10)", "neutral": "#383835",
    "muted-mark": "#5d5c57", "accent": CATEGORICAL_DARK[0], "good": "#0ca30c", "warning": "#fab219",
    "serious": "#ec835a", "critical": "#d03b3b", "good-text": "#0ca30c",
    "seq-1": SEQ_BLUE[600], "seq-2": SEQ_BLUE[450], "seq-3": SEQ_BLUE[300], "seq-4": SEQ_BLUE[150],
    "seq-track": "#1f2a3a", "neg-1": SEQ_RED[650], "neg-2": SEQ_RED[450], "neg-3": SEQ_RED[250],
    "on-seq-1": "#ffffff", "on-seq-2": "#ffffff", "on-seq-3": "#0b0b0b", "on-seq-4": "#0b0b0b",
    "on-neg-1": "#ffffff", "on-neg-2": "#ffffff", "on-neg-3": "#0b0b0b",
}


def _vars(tokens: dict, cats: list[str]) -> str:
    lines = [f"  --{k}: {v};" for k, v in tokens.items()]
    lines += [f"  --s{i}: {c};" for i, c in enumerate(cats, 1)]
    return "\n".join(lines)


def css_tokens() -> str:
    light, dark = _vars(LIGHT, CATEGORICAL_LIGHT), _vars(DARK, CATEGORICAL_DARK)
    return (f":root {{\n  color-scheme: light;\n{light}\n}}\n"
            f"@media (prefers-color-scheme: dark) {{\n  :root:not([data-theme=\"light\"]) {{\n  color-scheme: dark;\n"
            f"{dark}\n  }}\n}}\n"
            f":root[data-theme=\"dark\"] {{\n  color-scheme: dark;\n{dark}\n}}\n"
            f"@media print {{\n  :root, :root[data-theme=\"dark\"] {{\n  color-scheme: light;\n{light}\n  }}\n}}\n")


def series(i: int) -> str:
    """CSS colour for categorical slot i (1-based, fixed order, never cycled)."""
    if not 1 <= i <= len(CATEGORICAL_LIGHT):
        return "var(--muted-mark)"
    return f"var(--s{i})"
