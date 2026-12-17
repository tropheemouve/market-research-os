"""Market sizing: top-down, bottom-up, supply-side, triangulation, TAM/SAM/SOM, CAGR, sensitivity."""

from __future__ import annotations

from . import REGISTRY, calculator, num, share

ROUND_SHARES = {0.001, 0.005, 0.01, 0.02, 0.03, 0.05, 0.1}


@calculator("top_down", "category volume × chain of share filters (every filter should cite a claim)")
def top_down(inputs):
    value = num(inputs, "base", lo=0)
    steps = [{"name": "base", "value": value}]
    for f in inputs.get("filters", []):
        s = share(f, "share")
        value *= s
        steps.append({"name": f.get("name", "filter"), "share": s, "value": value})
    return ({"value": value, "unit": inputs.get("unit"), "steps": steps},
            "value = base × Π(filter shares)", [] if inputs.get("filters") else ["NO_FILTERS"])


@calculator("bottom_up", "SAM = N × p × f × P̄ (customers × share with need × purchases/year × average ticket)")
def bottom_up(inputs):
    n = num(inputs, "N", lo=0)
    p = share(inputs, "p")
    f = num(inputs, "f", lo=0)
    price = num(inputs, "price", lo=0)
    customers = n * p
    volume = customers * f
    return ({"customers": customers, "purchases": volume, "value": volume * price, "unit": inputs.get("unit")},
            "value = N × p × f × P̄; customers = N × p; purchases = N × p × f", [])


@calculator("supply_side", "sum of known players' revenues + tail (share of market or absolute value)")
def supply_side(inputs):
    players = inputs.get("players") or []
    known = sum(num(pl, "revenue", lo=0) for pl in players)
    warnings = [] if players else ["NO_PLAYERS"]
    if "tail_share" in inputs:
        t = share(inputs, "tail_share")
        if t >= 1:
            raise ValueError("tail_share must be < 1")
        total = known / (1 - t)
        formula = "total = Σ known revenues / (1 − tail_share)"
    else:
        total = known + num(inputs, "tail_value", lo=0, default=0.0)
        formula = "total = Σ known revenues + tail_value"
    return {"known": known, "tail": total - known, "value": total, "players": len(players)}, formula, warnings


@calculator("triangulate", "compare independent estimates: ratio max/min → CONSISTENT ≤2, CHECK ≤3, DIVERGENT >3")
def triangulate(inputs):
    vals = [(v.get("name", f"v{i}"), num(v, "value", lo=0)) for i, v in enumerate(inputs.get("values", []))]
    if len(vals) < 2:
        return {"flag": "INSUFFICIENT"}, "needs ≥2 estimates", ["NEED_TWO_ESTIMATES"]
    lo, hi = min(v for _, v in vals), max(v for _, v in vals)
    ratio = hi / lo if lo > 0 else None
    flag = "DIVERGENT" if ratio is None or ratio > 3 else "CHECK" if ratio > 2 else "CONSISTENT"
    warnings = [] if flag == "CONSISTENT" else [f"{flag}: look for the broken assumption, do not average"]
    return ({"min": lo, "max": hi, "ratio": ratio, "flag": flag,
             "estimates": [{"name": n, "value": v} for n, v in vals]},
            "ratio = max / min; flags per the 2–3× rule (M-B5 task 4)", warnings)


@calculator("tam_sam_som", "TAM → SAM via filters → SOM via sales/channel capacity (not '1% of market')")
def tam_sam_som(inputs):
    tam = num(inputs, "tam", lo=0)
    sam = tam
    steps = []
    for f in inputs.get("sam_filters", []):
        sam *= share(f, "share")
        steps.append({"name": f.get("name"), "share": f["share"], "sam": sam})
    warnings = []
    cap = inputs.get("capacity")
    if cap:
        if "reps" in cap:
            customers = num(cap, "reps", lo=0) * num(cap, "deals_per_rep_per_year", lo=0) * num(cap, "years", lo=0)
        else:
            customers = num(cap, "channel_customers", lo=0)
        som = customers * num(cap, "avg_deal", lo=0)
        basis = "capacity"
    elif "som_share" in inputs:
        s = share(inputs, "som_share")
        som = sam * s
        basis = "share"
        if s in ROUND_SHARES:
            warnings.append("ROUND_SHARE_WITHOUT_CAPACITY: justify SOM with sales/marketing capacity")
    else:
        som, basis = None, "missing"
        warnings.append("SOM_MISSING")
    if som is not None and som > sam:
        warnings.append("SOM_EXCEEDS_SAM")
    return ({"tam": tam, "sam": sam, "som": som, "som_basis": basis,
             "som_share_of_sam": (som / sam) if som is not None and sam else None, "steps": steps},
            "SAM = TAM × Π(filters); SOM = reps × deals/rep/yr × years × avg deal (or channel customers × deal)",
            warnings)


@calculator("cagr", "compound annual growth rate: (end/start)^(1/years) − 1")
def cagr(inputs):
    start, end, years = num(inputs, "start", lo=0), num(inputs, "end", lo=0), num(inputs, "years", lo=0)
    if start == 0 or years == 0:
        raise ValueError("start and years must be > 0")
    return {"cagr": (end / start) ** (1 / years) - 1}, "CAGR = (end / start)^(1 / years) − 1", []


@calculator("sensitivity", "tornado data: vary each input low/high in a target calc, sorted by output spread")
def sensitivity(inputs):
    target = inputs.get("target")
    if target not in REGISTRY or target == "sensitivity":
        raise ValueError(f"unknown target calc {target!r}")
    base = dict(inputs.get("base", {}))
    out_key = inputs.get("output", "value")
    fn = REGISTRY[target].func

    def output(values):
        res, _, _ = fn(values)
        return float(res[out_key])

    base_out = output(base)
    rows = []
    for name, (low, high) in inputs.get("vary", {}).items():
        lo_out = output(dict(base, **{name: low}))
        hi_out = output(dict(base, **{name: high}))
        rows.append({"input": name, "low": low, "high": high, "base_input": base.get(name),
                     "out_low": lo_out, "out_high": hi_out, "spread": abs(hi_out - lo_out)})
    rows.sort(key=lambda r: r["spread"], reverse=True)
    return ({"target": target, "output": out_key, "base_output": base_out, "rows": rows,
             "top_drivers": [r["input"] for r in rows[:3]]},
            f"for each input: {target}(low) and {target}(high), others at base; sort by |Δ|",
            [] if rows else ["NOTHING_TO_VARY"])
