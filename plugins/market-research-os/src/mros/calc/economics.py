"""Marketing economics and forecasts: unit economics, ATAR, Bass, cohorts, scenarios, breakeven."""

from __future__ import annotations

from . import REGISTRY, calculator, num, share


@calculator("unit_economics", "CAC, LTV, LTV/CAC, CAC payback (months) from spend, customers, ARPU, margin, churn")
def unit_economics(inputs):
    cac = num(inputs, "cac", lo=0) if "cac" in inputs else (
        num(inputs, "marketing_spend", lo=0) / num(inputs, "new_customers", lo=1))
    arpu = num(inputs, "arpu", lo=0)
    gm = share(inputs, "gross_margin")
    warnings = []
    if "monthly_churn" in inputs:
        churn = share(inputs, "monthly_churn")
        if churn == 0:
            raise ValueError("monthly_churn must be > 0")
        lifetime = 1 / churn
    else:
        lifetime = num(inputs, "lifetime_months", lo=0)
    if not inputs.get("retention_measured", False):
        warnings.append("RETENTION_ASSUMED: churn/lifetime is an assumption until measured — mark it as such")
    ltv = arpu * gm * lifetime
    monthly_gp = arpu * gm
    return ({"cac": cac, "ltv": ltv, "ltv_to_cac": ltv / cac if cac else None,
             "cac_payback_months": cac / monthly_gp if monthly_gp else None, "ltv_minus_cac": ltv - cac,
             "lifetime_months": lifetime},
            "CAC = spend / new customers; LTV = ARPU × GM × lifetime (lifetime = 1/churn); payback = CAC / (ARPU × GM)",
            warnings)


@calculator("atar", "ATAR: target × aware × available × tried × repeated × frequency × price")
def atar(inputs):
    target = num(inputs, "target_market", lo=0)
    aware, avail = share(inputs, "awareness"), share(inputs, "availability")
    trial, repeat = share(inputs, "trial"), share(inputs, "repeat")
    freq, price = num(inputs, "frequency", lo=0), num(inputs, "price", lo=0)
    triers = target * aware * avail * trial
    repeaters = triers * repeat
    units = repeaters * freq
    return ({"aware": target * aware, "available": target * aware * avail, "triers": triers,
             "repeaters": repeaters, "units": units, "revenue": units * price},
            "sales = target market × awareness × availability × trial × repeat × frequency × price "
            "(M-D13, Crawford; Lehmann & Winer)", [])


@calculator("bass", "Bass diffusion: new adopters n(t) = (p + q·N(t−1)/m)·(m − N(t−1))")
def bass(inputs):
    p, q, m = num(inputs, "p", lo=0), num(inputs, "q", lo=0), num(inputs, "m", lo=0)
    periods = int(num(inputs, "periods", lo=1, default=10))
    cum, rows = 0.0, []
    for t in range(1, periods + 1):
        new = (p + q * cum / m) * (m - cum) if m else 0.0
        cum += new
        rows.append({"period": t, "new": new, "cumulative": cum})
    peak = max(rows, key=lambda r: r["new"])
    return ({"periods": rows, "peak_period": peak["period"], "peak_new": peak["new"]},
            "n(t) = (p + q · N(t−1) / m) · (m − N(t−1)); p, q from analogous categories", [])


@calculator("cohort_forecast", "monthly acquisition by channel × retention curve × ARPU → actives and revenue")
def cohort_forecast(inputs):
    months = int(num(inputs, "months", lo=1))
    retention = [float(x) for x in inputs.get("retention", [1.0])]
    arpu = num(inputs, "arpu", lo=0)
    acq = inputs.get("acquisition", {})

    def acquired(channel_val, month):
        if isinstance(channel_val, list):
            return float(channel_val[month]) if month < len(channel_val) else float(channel_val[-1])
        return float(channel_val)

    rows, cum_rev = [], 0.0
    for m in range(months):
        active = 0.0
        for c in range(m + 1):
            age = m - c
            ret = retention[age] if age < len(retention) else retention[-1]
            active += sum(acquired(v, c) for v in acq.values()) * ret
        rev = active * arpu
        cum_rev += rev
        rows.append({"month": m + 1, "new": sum(acquired(v, m) for v in acq.values()), "active": active,
                     "revenue": rev, "cumulative_revenue": cum_rev})
    warnings = [] if inputs.get("retention_measured") else ["RETENTION_ASSUMED"]
    return ({"months": rows, "total_revenue": cum_rev},
            "active(m) = Σ_c new(c) × retention(m − c); revenue = active × ARPU", warnings)


@calculator("scenarios", "pessimistic/base/optimistic runs of a target calc that differ in 3–4 key assumptions")
def scenarios(inputs):
    target = inputs.get("target")
    if target not in REGISTRY or target in ("scenarios", "sensitivity", "breakeven"):
        raise ValueError(f"unknown target calc {target!r}")
    base = dict(inputs.get("base", {}))
    fn = REGISTRY[target].func
    out, warnings = {}, []
    for name, overrides in inputs.get("scenarios", {}).items():
        res, _, w = fn(dict(base, **overrides))
        out[name] = {"overrides": overrides, "result": res}
        warnings += [f"{name}: {x}" for x in w]
        if name != "base":
            if not 3 <= len(overrides) <= 4:
                warnings.append(f"SCENARIO_ASSUMPTION_COUNT {name}: {len(overrides)} overrides (methodology: 3–4)")
            ratios = {round(float(v) / float(base[k]), 6) for k, v in overrides.items()
                      if k in base and isinstance(v, int | float) and float(base[k]) != 0}
            if len(ratios) == 1 and len(overrides) > 1 and ratios != {1.0}:
                warnings.append(f"UNIFORM_UPLIFT_SCENARIO {name}: every assumption scaled by the same factor")
    return ({"target": target, "scenarios": out},
            f"{target}(base ⊕ scenario overrides) for each scenario", warnings)


@calculator("breakeven", "solve one input so that a target calc output equals a value (bisection)")
def breakeven(inputs):
    target = inputs.get("target")
    if target not in REGISTRY or target in ("breakeven", "scenarios", "sensitivity"):
        raise ValueError(f"unknown target calc {target!r}")
    base, var = dict(inputs.get("base", {})), inputs.get("variable")
    out_key, goal = inputs.get("output", "value"), float(inputs.get("target_value", 0.0))
    lo, hi = (float(x) for x in inputs.get("bounds", [0, 1]))
    fn = REGISTRY[target].func

    def g(x):
        res, _, _ = fn(dict(base, **{var: x}))
        return float(res[out_key]) - goal

    glo, ghi = g(lo), g(hi)
    if glo == 0:
        return {"variable": var, "value": lo}, "bisection", []
    if (glo < 0) == (ghi < 0):
        return {"variable": var, "value": None}, "bisection", ["NO_ROOT_IN_BOUNDS"]
    for _ in range(200):
        mid = (lo + hi) / 2
        gm = g(mid)
        if abs(gm) < 1e-9 or hi - lo < 1e-9:
            break
        if (gm < 0) == (glo < 0):
            lo, glo = mid, gm
        else:
            hi = mid
    return ({"variable": var, "value": (lo + hi) / 2, "output": out_key, "target_value": goal},
            f"find {var} such that {target}.{out_key} = {goal} (bisection)", [])
