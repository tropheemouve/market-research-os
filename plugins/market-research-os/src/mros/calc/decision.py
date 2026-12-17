"""Decision math: weighted scorecard with stop rules, assumption map, gate threshold check."""

from __future__ import annotations

from .. import registry
from . import calculator, num

OPS = {">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, "<": lambda a, b: a < b,
       "==": lambda a, b: a == b}


@calculator("scorecard", "Σ(weight × score)/5 on the 10 registry criteria, verdict by thresholds, stop rules")
def scorecard(inputs):
    sc = registry.load().scorecard
    scores = inputs.get("scores", {})
    completed = set(inputs.get("phases_completed", []))
    rows, total, warnings = [], 0.0, []
    for c in sc["criteria"]:
        entry = scores.get(c["id"])
        if entry is None:
            raise ValueError(f"missing score for criterion '{c['id']}'")
        s = entry["score"] if isinstance(entry, dict) else entry
        raw_score = num({"s": s}, "s", lo=1, hi=5)
        if raw_score != int(raw_score):
            raise ValueError(f"score for '{c['id']}' must be a whole number from 1 to 5, got {raw_score}")
        s = int(raw_score)
        evidence = entry.get("evidence", []) if isinstance(entry, dict) else []
        if not evidence:
            warnings.append(f"NO_EVIDENCE {c['id']}: scores must rest on evidence from phases {c['phases']}")
        points = c["weight"] * s / 5
        total += points
        rows.append({"id": c["id"], "name_ru": c["name_ru"], "weight": c["weight"], "score": s,
                     "points": points, "evidence": evidence})
    by_id = {r["id"]: r["score"] for r in rows}
    stops = []
    for rule in sc["stop_rules"]:
        if by_id.get(rule["criterion"]) != rule["score"]:
            continue
        if rule["id"] == "no_demand_after_f5" and "F5" not in completed:
            continue
        if rule["id"] == "economics_unfixable" and inputs.get("economics_fix_path"):
            continue
        stops.append(rule["id"])
    th = sc["thresholds"]
    if stops:
        verdict = "kill"
    elif total >= th["go"]["min"]:
        verdict = "go"
    elif total >= th["conditional_or_pivot"]["min"]:
        verdict = "conditional_or_pivot"
    else:
        verdict = "kill"
    return ({"criteria": rows, "total": total, "verdict": verdict, "stop_rules_triggered": stops},
            "total = Σ(weight × score) / 5; go ≥70, 50–69 conditional/pivot, <50 kill; stop rules override", warnings)


@calculator("assumption_map", "importance × evidence → quadrant and test order (important & unevidenced first)")
def assumption_map(inputs):
    items = []
    # hypotheses.yaml keeps them in six groups; accept that file as it is
    listed = inputs.get("hypotheses") or [h for group in inputs.values() if isinstance(group, list) for h in group]
    if not listed:
        raise ValueError("no hypotheses: pass hypotheses.yaml or {\"hypotheses\": [{id, statement_ru, importance, evidence}]}")
    for h in listed:
        imp, ev = int(num(h, "importance", lo=1, hi=5)), int(num(h, "evidence", lo=1, hi=5))
        quadrant = ("test_first" if imp >= 3 and ev <= 2 else "known" if imp >= 3 else
                    "defer" if ev <= 2 else "ignore")
        items.append({"id": h["id"], "statement_ru": h.get("statement_ru", ""), "importance": imp, "evidence": ev,
                      "quadrant": quadrant})
    order = {"test_first": 0, "known": 1, "defer": 2, "ignore": 3}
    items.sort(key=lambda x: (order[x["quadrant"]], -x["importance"], x["evidence"], x["id"]))
    for i, it in enumerate(items, 1):
        it["test_order"] = i
    return ({"hypotheses": items, "test_first": [x["id"] for x in items if x["quadrant"] == "test_first"]},
            "quadrant: importance ≥3 & evidence ≤2 → test first (Bland assumption map)",
            [] if items else ["NO_HYPOTHESES"])


@calculator("gate_check", "thresholds vs measured values → pass / borderline (±10% or weak evidence) / fail")
def gate_check(inputs):
    rows, warnings = [], []
    measured = inputs.get("measured", {})
    # a field stage modelled on assumptions measures nothing in the field: volume thresholds are "not_measured"
    # instead of failing, and the outcome is "preliminary" at best (PROTOCOL section 9a)
    assumed = inputs.get("basis") == "assumptions"
    for th in inputs.get("thresholds", []):
        metric, op, thr = th["metric"], th["op"], float(th["value"])
        m = measured.get(metric)
        if m is None:
            rows.append({"metric": metric, "op": op, "threshold": thr, "value": None,
                         "outcome": "not_measured" if assumed else "fail",
                         "reason": "not measured: stage modelled on assumptions" if assumed else "not measured"})
            continue
        value = float(m["value"] if isinstance(m, dict) else m)
        level = m.get("evidence_level") if isinstance(m, dict) else None
        ref = m.get("ref") if isinstance(m, dict) else None
        ok = OPS[op](value, thr)
        near = op != "==" and thr != 0 and abs(value - thr) <= 0.1 * abs(thr)
        required = th.get("required_level")
        weak = required is not None and (level is None or level < required)
        if op == "==":
            outcome = "pass" if ok else "fail"
        elif near:
            outcome = "borderline"
        else:
            outcome = "pass" if ok else "fail"
        if outcome == "pass" and weak:
            outcome = "borderline"
        reason = ("within ±10% of threshold" if near else "evidence level below required" if weak and ok else
                  "meets threshold" if ok else "misses threshold")
        rows.append({"metric": metric, "op": op, "threshold": thr, "value": value, "evidence_level": level,
                     "ref": ref, "outcome": outcome, "reason": reason})
    outcomes = {r["outcome"] for r in rows} - {"not_measured"}
    overall = "fail" if "fail" in outcomes else "borderline" if "borderline" in outcomes else "pass"
    if assumed and overall != "fail":
        overall = "preliminary"
    elif not rows:
        overall = "pass"
        warnings.append("NO_THRESHOLDS: gate has no numeric thresholds — decision rests on the qualitative criterion")
    tripped = []
    for kc in inputs.get("kill_criteria", []):
        if not isinstance(kc, dict) or kc.get("metric") not in measured:
            continue
        m = measured[kc["metric"]]
        value = float(m["value"] if isinstance(m, dict) else m)
        if OPS[kc["op"]](value, float(kc["value"])):
            tripped.append({"id": kc["id"], "metric": kc["metric"], "value": value, "action": kc["action"],
                            "text_ru": kc["text_ru"]})
    result = {"gate": inputs.get("gate"), "criteria": rows, "outcome": overall}
    if tripped:
        result["outcome"] = "fail"
        result["kill_criteria_tripped"] = tripped
        warnings.append("KILL_CRITERIA_TRIPPED: " + ", ".join(k["id"] for k in tripped))
    return (result,
            "per threshold: pass if met and outside ±10% band; borderline inside band or weak evidence; else fail; "
            "any tripped kill criterion (metric op value is true) forces fail",
            warnings)


@calculator("weighted_score", "generic weighted score per option: Σ(weight × score) / Σ weight, ranked (segments, channels)")
def weighted_score(inputs):
    criteria = inputs.get("criteria", [])
    if not criteria:
        raise ValueError("provide criteria [{name, weight}]")
    total_w = sum(num(c, "weight", lo=0) for c in criteria)
    if total_w == 0:
        raise ValueError("weights sum to 0")
    rows = []
    for opt in inputs.get("options", []):
        missing = [c["name"] for c in criteria if c["name"] not in opt.get("scores", {})]
        if missing:
            raise ValueError(f"option {opt.get('name')!r} lacks scores for {missing}")
        s = sum(float(c["weight"]) * float(opt["scores"][c["name"]]) for c in criteria) / total_w
        rows.append({"name": opt["name"], "score": s})
    rows.sort(key=lambda r: (-r["score"], r["name"]))
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    return {"options": rows, "weights_total": total_w}, "score = Σ(weight × score) / Σ weight", []
