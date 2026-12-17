"""Survey math: sample size, margin of error, Wilson CI, A/B test, cross-tabs, MaxDiff counts, Kano classification."""

from __future__ import annotations

import math
from collections import Counter, defaultdict

from . import calculator, num, rows_from, share


def sample_size_for(e: float, p: float = 0.5, z: float = 1.96) -> int:
    return math.ceil(round(z * z * p * (1 - p) / (e * e), 6))


def wilson(successes: float, n: float, z: float = 1.96) -> tuple[float, float]:
    if n <= 0:
        return 0.0, 0.0
    phat = successes / n
    denom = 1 + z * z / n
    centre = (phat + z * z / (2 * n)) / denom
    half = z * math.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


@calculator("sample_size", "n = z²·p(1−p)/e² for a proportion (random sample; panels add source bias)")
def sample_size(inputs):
    p = share(inputs, "p", default=0.5)
    z = num(inputs, "z", lo=0, default=1.96)
    margins = inputs.get("margins") or [inputs.get("e")]
    if margins == [None]:
        raise ValueError("provide 'e' (e.g. 0.05) or 'margins' list")
    rows = [{"e": float(e), "n": sample_size_for(float(e), p, z)} for e in margins]
    result = {"rows": rows} if len(rows) > 1 else rows[0]
    return result, "n = ceil(z² · p(1 − p) / e²), rounded to 6 decimals before ceil", []


@calculator("margin_of_error", "e = z·√(p(1−p)/n)")
def margin_of_error(inputs):
    n = num(inputs, "n", lo=1)
    p = share(inputs, "p", default=0.5)
    z = num(inputs, "z", lo=0, default=1.96)
    e = z * math.sqrt(p * (1 - p) / n)
    warnings = ["SMALL_GROUP: subgroup conclusions at n<100 are unreliable"] if n < 100 else []
    return {"e": e, "e_pp": e * 100}, "e = z · √(p(1 − p) / n)", warnings


@calculator("proportion_ci", "Wilson score interval for a share")
def proportion_ci(inputs):
    k = num(inputs, "successes", lo=0)
    n = num(inputs, "n", lo=1)
    if k > n:
        raise ValueError("successes > n")
    lo, hi = wilson(k, n, num(inputs, "z", lo=0, default=1.96))
    return ({"share": k / n, "ci_low": lo, "ci_high": hi, "half_width_pp": (hi - lo) * 50},
            "Wilson score interval", ["SMALL_GROUP"] if n < 100 else [])


@calculator("ab_test", "two variants' conversion: difference, Newcombe 95% CI and two-sided z-test p-value")
def ab_test(inputs):
    xa, na = num(inputs, "conversions_a", lo=0), num(inputs, "visitors_a", lo=1)
    xb, nb = num(inputs, "conversions_b", lo=0), num(inputs, "visitors_b", lo=1)
    if xa > na or xb > nb:
        raise ValueError("conversions cannot exceed visitors")
    pa, pb = xa / na, xb / nb
    la, ua = wilson(xa, na)
    lb, ub = wilson(xb, nb)
    diff = pb - pa
    lo = diff - math.sqrt((pb - lb) ** 2 + (ua - pa) ** 2)
    hi = diff + math.sqrt((ub - pb) ** 2 + (pa - la) ** 2)
    pooled = (xa + xb) / (na + nb)
    se = math.sqrt(pooled * (1 - pooled) * (1 / na + 1 / nb))
    z = diff / se if se else 0.0
    p_value = math.erfc(abs(z) / math.sqrt(2))
    warnings = []
    if min(xa, xb, na - xa, nb - xb) < 5:
        warnings.append("SMALL_COUNTS: fewer than 5 successes or failures in a variant — the z-test is unreliable")
    significant = p_value < 0.05 and not (lo <= 0 <= hi)
    return ({"rate_a": pa, "rate_b": pb, "diff": diff, "diff_ci": [lo, hi], "z": z, "p_value": p_value,
             "significant": significant, "winner": ("b" if diff > 0 else "a") if significant else None},
            "diff = p_b − p_a; CI by Newcombe (Wilson hybrid); z = diff / √(p̄(1−p̄)(1/n_a + 1/n_b)); "
            "p = erfc(|z|/√2); significant when p < 0.05 and the CI excludes 0", warnings)


@calculator("crosstab", "counts, column shares and Wilson CIs for row × column variables (rows or csv)")
def crosstab(inputs):
    rows = rows_from(inputs)
    rv, cv = inputs.get("row"), inputs.get("col")
    if not rv or not cv:
        raise ValueError("provide 'row' and 'col' variable names")
    counts: dict[str, Counter] = defaultdict(Counter)
    col_tot: Counter = Counter()
    for r in rows:
        if rv not in r or cv not in r:
            raise ValueError(f"row missing '{rv}' or '{cv}'")
        counts[str(r[rv])][str(r[cv])] += 1
        col_tot[str(r[cv])] += 1
    cols = sorted(col_tot)
    table = []
    for rkey in sorted(counts):
        cells = {}
        for c in cols:
            k = counts[rkey][c]
            lo, hi = wilson(k, col_tot[c])
            cells[c] = {"n": k, "share": k / col_tot[c] if col_tot[c] else 0.0, "ci_low": lo, "ci_high": hi}
        table.append({"row": rkey, "cells": cells})
    warnings = []
    for c in cols:
        if col_tot[c] < 30:
            warnings.append(f"VERY_SMALL_GROUP {c}: n={col_tot[c]} (<30, margin ≈ ±18–22 pp)")
        elif col_tot[c] < 100:
            warnings.append(f"SMALL_GROUP {c}: n={col_tot[c]} (<100)")
    return ({"row_var": rv, "col_var": cv, "columns": {c: col_tot[c] for c in cols}, "table": table,
             "total": len(rows)}, "share = n(row, col) / n(col); CI = Wilson", warnings)


@calculator("maxdiff_counts", "MaxDiff count scores: (best − worst) / appearances per item")
def maxdiff_counts(inputs):
    best, worst, shown = Counter(), Counter(), Counter()
    for task in inputs.get("tasks", []):
        for item in task["shown"]:
            shown[item] += 1
        if task["best"] not in task["shown"] or task["worst"] not in task["shown"]:
            raise ValueError("best/worst must be among shown items")
        best[task["best"]] += 1
        worst[task["worst"]] += 1
    if not shown:
        raise ValueError("no tasks")
    items = [{"item": i, "best": best[i], "worst": worst[i], "appearances": shown[i],
              "score": (best[i] - worst[i]) / shown[i]} for i in shown]
    items.sort(key=lambda x: (-x["score"], x["item"]))
    for rank, it in enumerate(items, 1):
        it["rank"] = rank
    return {"items": items}, "score = (best − worst) / appearances", []


KANO_ANSWERS = ["like", "expect", "neutral", "live_with", "dislike"]
KANO_TABLE = {  # functional answer → dysfunctional answer → category
    "like": ["Q", "A", "A", "A", "O"],
    "expect": ["R", "I", "I", "I", "M"],
    "neutral": ["R", "I", "I", "I", "M"],
    "live_with": ["R", "I", "I", "I", "M"],
    "dislike": ["R", "R", "R", "R", "Q"],
}
KANO_NAMES = {"A": "attractive", "O": "one-dimensional", "M": "must-be", "I": "indifferent", "R": "reverse",
              "Q": "questionable"}


@calculator("kano", "Kano classification per respondent and majority category per feature")
def kano(inputs):
    per_feature: dict[str, Counter] = defaultdict(Counter)
    for r in rows_from(inputs):
        fa, da = r["functional"], r["dysfunctional"]
        if fa not in KANO_ANSWERS or da not in KANO_ANSWERS:
            raise ValueError(f"answers must be one of {KANO_ANSWERS}")
        per_feature[r["feature"]][KANO_TABLE[fa][KANO_ANSWERS.index(da)]] += 1
    out = []
    for feat in sorted(per_feature):
        cnt = per_feature[feat]
        top = sorted(cnt.items(), key=lambda kv: (-kv[1], "MOAIRQ".find(kv[0])))[0][0]  # ties: M > O > A > I
        out.append({"feature": feat, "counts": dict(cnt), "category": top, "category_name": KANO_NAMES[top],
                    "n": sum(cnt.values())})
    return {"features": out}, "Kano evaluation table (functional × dysfunctional), majority rule", []
