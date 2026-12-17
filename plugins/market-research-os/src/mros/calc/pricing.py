"""Pricing research: Van Westendorp price sensitivity meter, Gabor-Granger demand curve."""

from __future__ import annotations

from bisect import bisect_left, bisect_right

from . import calculator, num, rows_from

VW_FIELDS = ("too_cheap", "cheap", "expensive", "too_expensive")


def _desc_curve(values: list[float]):
    """Share of respondents whose threshold ≥ p, linearly interpolated between observed thresholds."""
    v = sorted(values)
    n = len(v)
    pts = [(x, (n - bisect_left(v, x)) / n) for x in sorted(set(v))]

    def f(p: float) -> float:
        if p <= pts[0][0]:
            return 1.0
        if p > pts[-1][0]:
            return 0.0
        return _interp(pts, p)
    return f


def _asc_curve(values: list[float]):
    """Share of respondents whose threshold ≤ p, linearly interpolated between observed thresholds."""
    v = sorted(values)
    n = len(v)
    pts = [(x, bisect_right(v, x) / n) for x in sorted(set(v))]

    def f(p: float) -> float:
        if p < pts[0][0]:
            return 0.0
        if p >= pts[-1][0]:
            return 1.0
        return _interp(pts, p)
    return f


def _interp(pts, p):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:], strict=False):
        if x0 <= p <= x1:
            return y0 if x1 == x0 else y0 + (y1 - y0) * (p - x0) / (x1 - x0)
    return pts[-1][1]


def _cross(f, g, lo: float, hi: float, steps: int = 4000) -> float | None:
    step = (hi - lo) / steps
    prev_p, prev_d = lo, f(lo) - g(lo)
    for i in range(1, steps + 1):
        p = lo + i * step
        d = f(p) - g(p)
        if d == 0:
            return p
        if (prev_d < 0) != (d < 0):
            return prev_p + (p - prev_p) * (prev_d / (prev_d - d))
        prev_p, prev_d = p, d
    return None


@calculator("van_westendorp", "PSM: OPP, IPP, PMC, PME and the range of acceptable prices [PMC, PME]")
def van_westendorp(inputs):
    rows = rows_from(inputs)
    data = {k: [float(r[k]) for r in rows] for k in VW_FIELDS}
    warnings = []
    inconsistent = sum(1 for r in rows if not (float(r["too_cheap"]) <= float(r["cheap"]) <= float(r["expensive"])
                                                <= float(r["too_expensive"])))
    if inconsistent:
        warnings.append(f"INCONSISTENT_RESPONSES: {inconsistent} respondents violate too_cheap ≤ cheap ≤ expensive ≤ too_expensive")
    if len(rows) < 100:
        warnings.append(f"SMALL_SAMPLE: n={len(rows)} (<100)")
    too_cheap, cheap = _desc_curve(data["too_cheap"]), _desc_curve(data["cheap"])
    expensive, too_exp = _asc_curve(data["expensive"]), _asc_curve(data["too_expensive"])
    lo = min(min(v) for v in data.values())
    hi = max(max(v) for v in data.values())
    points = {
        "OPP": _cross(too_cheap, too_exp, lo, hi),
        "IPP": _cross(cheap, expensive, lo, hi),
        "PMC": _cross(too_cheap, lambda p: 1 - cheap(p), lo, hi),
        "PME": _cross(too_exp, lambda p: 1 - expensive(p), lo, hi),
    }
    grid = [lo + (hi - lo) * i / 40 for i in range(41)]
    curves = [{"price": p, "too_cheap": too_cheap(p), "cheap": cheap(p), "expensive": expensive(p),
               "too_expensive": too_exp(p)} for p in grid]
    if max(data["too_cheap"]) < min(data["too_expensive"]):
        warnings.append("NO_OVERLAP: nobody's «too cheap» reaches anybody's «too expensive»; OPP is interpolated across an "
                        "empty interval, so report the range PMC–PME and not a point")
    if None in points.values():
        warnings.append("NO_INTERSECTION for: " + ",".join(k for k, v in points.items() if v is None))
    return ({**points, "range": [points["PMC"], points["PME"]], "n": len(rows), "currency": inputs.get("currency"),
             "curves": curves},
            "OPP = too_cheap ∩ too_expensive; IPP = cheap ∩ expensive; PMC = too_cheap ∩ (1 − cheap); "
            "PME = too_expensive ∩ (1 − expensive); curves = interpolated cumulative shares", warnings)


@calculator("gabor_granger", "demand curve from price points; revenue index and revenue-maximizing price")
def gabor_granger(inputs):
    pts = sorted(({"price": num(p, "price", lo=0), "share": num(p, "share", lo=0, hi=1)}
                  for p in inputs.get("points", [])), key=lambda x: x["price"])
    if len(pts) < 2:
        raise ValueError("need at least two price points")
    warnings = []
    for a, b in zip(pts, pts[1:], strict=False):
        if b["share"] > a["share"]:
            warnings.append(f"NON_MONOTONIC: share rises from {a['price']} to {b['price']}")
        mid_q, mid_p = (a["share"] + b["share"]) / 2, (a["price"] + b["price"]) / 2
        b["arc_elasticity"] = (((b["share"] - a["share"]) / mid_q) / ((b["price"] - a["price"]) / mid_p)
                               if mid_q and b["price"] != a["price"] else None)
    for p in pts:
        p["revenue_index"] = p["price"] * p["share"]
    best = max(pts, key=lambda x: x["revenue_index"])
    return ({"curve": pts, "revenue_max_price": best["price"], "revenue_max_share": best["share"]},
            "revenue index = price × share willing to buy; arc elasticity between adjacent points", warnings)
