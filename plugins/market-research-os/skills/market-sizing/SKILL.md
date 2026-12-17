---
name: market-sizing
description: "Use when someone asks how big a market is, whether the numbers add up, or what share they could win. Sizes TAM, SAM and SOM with top-down, bottom-up and supply-side methods, triangulates them, derives SOM from capacity, computes growth rate and a sensitivity range, and lists what to validate in the field. Триггеры: «объём рынка», «TAM SAM SOM», «рост рынка», «сколько можем занять». For unit economics and revenue forecasts, see forecasting-and-economics."
metadata:
  version: 0.2.0
  stages: [M-B5, D2, F1, F3]
---

# Market sizing

## When to use
Size the market (M-B5, D2; v1 order of magnitude in F1, v2 on measured shares in F3) with several methods, triangulated.

## Rules
- All arithmetic via `mros calc`, never by hand. Inputs cite claims `{"value": 123, "claim": "C0012"}`; outputs become `derived` claims with `--derived-from K####`.
- Mark every input fact / estimate / assumption; a missing input is an `assumption` claim with `--confidence low`, never a silent number.
- Never top-down only: top-down + bottom-up (N × p × f × P̄), plus supply-side when player revenues are findable.
- Triangulation: max/min ≤2 → CONSISTENT; >2–3× → find the broken assumption. Never average divergent estimates; CHECK/DIVERGENT → `## Расхождение оценок`.
- SOM from capacity (reps × deals per rep × years × deal, or channel customers × deal), never "1 % of the market". Resolve ROUND_SHARE_WITHOUT_CAPACITY, SOM_EXCEEDS_SAM, SOM_MISSING.
- One year, currency, geo and nominal/real basis per calc.
- Ranges (low/base/high from sensitivity, not ±X%) and the number of customers next to money.
- Decision-critical inputs (N, p, price, player revenues): ≥2 independent sources or `--confidence low` "single-source".

## Steps
CLI: `mros` = `${CLAUDE_PLUGIN_ROOT}/scripts/mros`, run from the project folder, full path each time. `mros calc <name> --example` prints a sample input.

1. `mros registry show M-B5`; `mros claim list <ws> --phase F1`; collect input claims via web-research.
2. `mros calc top_down --in td.json --ws <ws> --phase F1`
3. `mros calc bottom_up --in bu.json --ws <ws> --phase F1` (F3 replaces assumed p, f with survey shares).
4. `mros calc supply_side --in ss.json --ws <ws> --phase F1`
5. `mros calc triangulate --in tri.json --ws <ws> --phase F1`
6. `mros calc tam_sam_som --in tss.json --ws <ws> --phase F1`
7. `mros calc cagr --in cagr.json --ws <ws> --phase F1` (consistent 3–5-year series).
8. `mros calc sensitivity --in sens.json --ws <ws> --phase F1` → top 2–3 drivers = field validation list.
9. `mros claim add … --kind derived --derived-from K0007` for SAM, SOM, customers, CAGR; charts `tam`, `tornado`; `mros calc gate_check …` vs the F0 threshold if requested.

## Output
- Every calc as `K####`; range table TAM/SAM/SOM with customers; triangulation verdict.
- Field validation list (driver, what to measure, precision); charts `tam` and `tornado`, titles state the conclusion.
- Gate statement: SAM vs threshold.

## References
- `references/procedure.md` — full procedure with examples — read when a step above is unclear or for edge cases (Sizing v1 vs v2, small B2B markets, common errors).
- `references/sizing-input-examples.md` — read when writing calc input or chart JSON.
