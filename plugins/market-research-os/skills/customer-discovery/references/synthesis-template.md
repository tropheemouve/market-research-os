# Synthesis templates

## 1. Per-interview sheet (fill right after the interview)

```
Respondent: R07   Segment: S2   Date: 2026-11-01   Source: S0031 (ingested transcript)
Lead / note-taker: … / …
Last case (story): …
Trigger: …
Pains (each with frequency and cost as stated):
  - P1 … | "verbatim" | how often: … | cost: …
Workaround / current solution and spend: …
Problem in respondent's top-3: yes / no / unclear
Decision maker / payer: …
JTBD: When …, I want to …, so I can …   Hired now: …   Would switch if: …
Choice attributes mentioned: …
Barriers / triggers: …
Customer vocabulary (verbatim): …
Commitment signals (level 4–5): …
Surprises / contradicts our hypotheses: …
Script changes needed: …
```

Each verbatim used in the report becomes a claim: `mros claim add <ws> --phase F2 --stage D3 --statement "…" --kind fact --level 2 --quote "S0031::verbatim"`.

## 2. Coding rows (input for crosstab)

```json
{"row": "code", "col": "segment", "rows": [
  {"respondent": "R07", "segment": "S2", "code": "pain/reconciliation-manual"},
  {"respondent": "R07", "segment": "S2", "code": "workaround/excel"},
  {"respondent": "R07", "segment": "S2", "code": "top3/yes"}
]}
```

Count with `mros calc crosstab --in codes.json --ws <ws> --phase F2`. For G2 shares, count respondents (one row per respondent per code), not mentions. Interval for a share: `mros calc proportion_ci` with `{"successes": k, "n": n}`.

## 3. Affinity map / problem backlog

| Theme | Codes | Interviews (n of N) per segment | Workaround / spend seen | Strongest evidence level | Verbatim |
| --- | --- | --- | --- | --- | --- |

Prioritize by frequency × impact: high/high first; low-frequency high-impact may matter for one segment.

## 4. JTBD statement

"When [situation], I want to [motivation], so I can [expected outcome]." Add: currently hired solution, its cost, switch triggers, anxieties about switching.

## 5. CJM As-Is

| Job step | What they do | Tools / people | Time / money lost | Pain (code) | Emotion | Evidence |
| --- | --- | --- | --- | --- | --- | --- |

## 6. Problem statement and HMW

Problem statement: "[Segment] struggles to [job step] because [cause]; today they [workaround], costing [measure]. Seen in n of N interviews [K…]."

HMW check:

| Variant | Example | Verdict |
| --- | --- | --- |
| Too broad | HMW make accounting better? | rewrite — no focus |
| Too narrow | HMW add an Excel import button? | rewrite — contains the solution |
| Good | HMW let a small-shop owner close the month without retyping bank statements? | keep |

## 7. Opportunity Solution Tree

```
Outcome (one measurable, tied to the North Star input metric)
├── Opportunity (customer need/pain from the backlog, with frequency)
│   ├── Solution idea
│   │   └── Experiment (assumption tested, metric, threshold)
```

## 8. RICE / Impact-Effort

| Opportunity | Reach (respondents or segment size claim) | Impact (1–3) | Confidence (evidence-based %) | Effort | RICE |
| --- | --- | --- | --- | --- | --- |

RICE is a relative ranking aid inside the team, not a market number: show the inputs, use it to order opportunities, and never cite a RICE score as a claim. Reach comes from counts already computed by crosstab or from sizing claims; Confidence reflects the evidence level reached, not optimism.

## 9. G2 input (gate_check)

Measured values come from crosstab/proportion_ci calcs: share_interviews_problem_top3, share_with_workaround_or_spend, interviews_per_segment. Run `mros calc gate_check --in g2.json --ws <ws> --phase F2`.
