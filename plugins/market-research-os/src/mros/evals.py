"""Static evals: prove that agent, skill and command files still teach the rules that matter.

Pattern grammar (after qa-skills `eval_patterns.py`, MIT, Petr Kindlmann; re-implemented):
  "A OR B"   — any alternative may match
  ".*"       — wildcard inside an alternative
  "(a|b)"    — group of alternatives inside a pattern
Matching is case-insensitive. A pattern with more than 4 words and no code characters is SEMANTIC: it needs an
LLM judge and is reported as `needs-judge`, never passed by substring matching.
Eval file: evals/<suite>.json = {"suite", "cases": [{"id", "target", "expected_patterns", "anti_patterns"}]}
"""

from __future__ import annotations

import glob
import json
import re
from pathlib import Path

from .console import CliError, echo
from .paths import project_root

CODE_CHARS = set("/_.()|*`$<>=[]{}#:")


def is_semantic(pattern: str) -> bool:
    return len(pattern.split()) > 4 and not (set(pattern) & CODE_CHARS)


def compile_alt(alt: str) -> re.Pattern:
    esc = re.escape(alt.strip())
    esc = esc.replace(r"\.\*", ".*").replace(r"\(", "(").replace(r"\)", ")").replace(r"\|", "|")
    try:
        return re.compile(esc, re.I | re.S)
    except re.error:  # unbalanced group etc.: fall back to a literal match instead of crashing the suite
        return re.compile(re.escape(alt.strip()), re.I | re.S)


def pattern_matches(pattern: str, text: str) -> bool | None:
    """True/False for deterministic patterns, None for semantic ones."""
    alts = [a for a in re.split(r"\s+OR\s+", pattern) if a.strip()]
    if any(is_semantic(a) for a in alts):
        return None
    return any(compile_alt(a).search(text) for a in alts)


def run_case(case: dict, root: Path) -> tuple[str, list[str]]:
    paths = sorted(glob.glob(str(root / case["target"])))
    if not paths:
        return "fail", [f"target not found: {case['target']}"]
    text = "\n".join(Path(p).read_text(encoding="utf-8") for p in paths)
    problems, needs_judge = [], False
    for pat in case.get("expected_patterns", []):
        res = pattern_matches(pat, text)
        if res is None:
            needs_judge = True
        elif not res:
            problems.append(f"expected not found: {pat}")
    for pat in case.get("anti_patterns", []):
        res = pattern_matches(pat, text)
        if res is None:
            needs_judge = True
        elif res:
            problems.append(f"anti-pattern present: {pat}")
    if problems:
        return "fail", problems
    return ("needs-judge", []) if needs_judge else ("pass", [])


def load_suites(directory: Path, suite: str | None) -> list[dict]:
    files = sorted(directory.glob("*.json"))
    suites = [json.loads(f.read_text(encoding="utf-8")) for f in files]
    if suite:
        suites = [s for s in suites if s["suite"] == suite]
        if not suites:
            raise CliError("UNKNOWN_SUITE", f"no eval suite '{suite}' in {directory}")
    return suites


def cmd_evals(args) -> int:
    if not args.static:
        raise CliError("LIVE_EVALS_NOT_SUPPORTED", "only --static evals run here; live evals need a model call")
    directory = Path(args.dir) if args.dir else project_root() / "evals"
    root = Path(args.root) if args.root else project_root()
    counts = {"pass": 0, "fail": 0, "needs-judge": 0}
    for s in load_suites(directory, args.suite):
        for case in s["cases"]:
            status, problems = run_case(case, root)
            counts[status] += 1
            if status != "pass" or args.verbose:
                echo(f"{status.upper():<11} {s['suite']}/{case['id']}  " + "; ".join(problems))
    total = sum(counts.values())
    rate = counts["pass"] / total if total else 0.0
    echo(f"EVALS static: pass={counts['pass']} fail={counts['fail']} needs-judge={counts['needs-judge']} "
         f"total={total} pass_rate={rate:.0%}")
    if counts["fail"] or (args.min_pass_rate is not None and rate * 100 < args.min_pass_rate):
        return 1
    return 0


def register(sub) -> None:
    p = sub.add_parser("evals", help="static evals over agent/skill/command files")
    p.add_argument("--static", action="store_true", required=True)
    p.add_argument("--suite")
    p.add_argument("--dir", help="directory with eval suites (default: ./evals)")
    p.add_argument("--root", help="root that case targets are relative to (default: current project)")
    p.add_argument("--min-pass-rate", type=float)
    p.add_argument("--verbose", action="store_true")
    p.set_defaults(func=cmd_evals)
