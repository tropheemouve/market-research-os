# market-sizing — full procedure (read on demand)


# Market sizing

## Purpose

Estimate the market's scale and ceiling with a transparent model: several independent methods, a triangulation check, TAM → SAM → SOM, dynamics and the 2–3 assumptions that matter most, which then go to the field. Every number has a source and a mark: fact / estimate / assumption / derived.

## Core rules

- **All arithmetic through `mros calc`.** Inputs cite claims: `{"value": 123, "claim": "C0012"}`. Outputs become `derived` claims with `--derived-from K####`.
- **Never top-down only.** Run at least top-down and bottom-up; add supply-side when player revenues are findable. Top-down «1% от миллиардного рынка» proves nothing.
- **Triangulation rule:** ratio max/min ≤2 → CONSISTENT; >2–3× → find the broken assumption (definition, year, currency, unit, double counting). **Never average** divergent estimates. CHECK/DIVERGENT → report section `## Расхождение оценок`.
- **SOM from capacity, not from "1% of market".** SOM = what sales and marketing capacity can win in 3 years (reps × deals per rep × years × average deal, or channel customers × deal). A round share (1%, 5%) without capacity is flagged by the calculator.
- **Fact / estimate / assumption marking** on every input. A missing input is an `assumption` claim with `--confidence low` and a note, never a silent number.
- **Same year, currency, geo, nominal/real basis** for all inputs of one calc. Convert first (rate as a claim, conversion via calc).
- **Money plus customers.** Always report the number of customers (N × p) next to money.
- **Ranges, not points.** Present low / base / high with the drivers; never a single precise number without sources.
- Decision-critical inputs (N, p, price, player revenues) need ≥2 independent sources or `--confidence low` "single-source".

## Procedure

1. Inputs: market definition (M-A2) — the boundaries for N; the brief's SAM threshold (F0). `mros registry show M-B5`; `mros claim list <ws> --phase F1`.
2. Collect input claims via web-research (statistics for N, filings for player revenues, price pages for the ticket). Mark each kind. JSON examples for every calculator: `references/sizing-input-examples.md`.
3. **Top-down** — category volume → segment through share filters, each filter with a source:
   `mros calc top_down --in td.json --ws <ws> --phase F1`
4. **Bottom-up** — SAM = N × p × f × P̄ (customers in the A2 boundaries × share with the need × purchases per year × average ticket):
   `mros calc bottom_up --in bu.json --ws <ws> --phase F1`
   In F1, p and f are usually assumptions; F3 replaces them with survey-measured shares.
5. **Supply-side** — sum of known players' revenues + tail (`tail_share` or `tail_value`, itself sourced or an assumption):
   `mros calc supply_side --in ss.json --ws <ws> --phase F1`
6. **Search-led cross-check (optional)** — demand volume from search data (Вордстат is a human task) only as a sanity check on the order of magnitude; it measures active searchers and undercounts latent demand. Never a primary method.
7. **Triangulate** — same layer, same year and currency:
   `mros calc triangulate --in tri.json --ws <ws> --phase F1`
   If CHECK/DIVERGENT: list the assumptions of each method side by side, find the broken one, fix it or record why it cannot be fixed. Do not average.
8. **TAM → SAM → SOM** — SAM = what our model, price and geography can serve; SOM from capacity:
   `mros calc tam_sam_som --in tss.json --ws <ws> --phase F1`
   Warnings `ROUND_SHARE_WITHOUT_CAPACITY`, `SOM_EXCEEDS_SAM`, `SOM_MISSING` must be resolved or reported.
9. **Dynamics** — CAGR over 3–5 years from a consistent series (same source, definition and currency basis); forecast drivers named:
   `mros calc cagr --in cagr.json --ws <ws> --phase F1`
10. **Sensitivity** — vary each key input low/high in the target calc:
    `mros calc sensitivity --in sens.json --ws <ws> --phase F1`
    The top 2–3 drivers become the **field validation list** (what M-C8 / F3 must measure, with the precision needed).
11. Record derived claims for SAM, SOM, customers, CAGR (`mros claim add … --kind derived --derived-from K0007`).
12. Charts: `stages/<p>/data/tam.json` (type `tam`, 2–4 levels, `calc_id`) and `stages/<p>/data/tornado.json` (type `tornado`, rows from the sensitivity output, `calc_id`). Titles state the conclusion (≥3 words), e.g. «SAM выше порога брифа».
13. Gate check against the F0 threshold (`mros calc gate_check …` if the orchestrator requests it) and digest per research-protocol.

## Sizing v1 vs v2

| | v1 (F1, M-B5 desk) | v2 (F3, M-B5 refinement) |
|---|---|---|
| Purpose | Order of magnitude: is SAM above the threshold at all? | SAM on measured shares; input for segment choice |
| p, f | Assumptions or desk proxies (`--confidence low`) | Measured by the M-C8 survey (≥100 responses per candidate segment), with confidence interval (`mros calc proportion_ci`) |
| Gate | G1: SAM v1 at least by order of magnitude above the threshold | G3: SAM v2 above the threshold; share with problem measured to ±10 pp or better |
| Reporting | Range, assumptions flagged, field validation list | Range narrowed by measurement; supersede v1 claims with `mros claim supersede` |

Small B2B market (hundreds of companies): count by registries and replace the survey with 30–50 interviews; statistics on a tiny population does not work.

## Range presentation

| Layer | Low | Base | High | Customers | Method / calc | Key assumption (kind) |
|---|---|---|---|---|---|---|
| TAM | | | | | [K####] | |
| SAM | | | | | [K####] | |
| SOM (3 yrs) | | | | | [K####] capacity | reps, deals/rep |

Low/high come from the sensitivity rows or scenario inputs, never from ±X% around base.

## Output contract

- Calcs: top_down, bottom_up, (supply_side), triangulate, tam_sam_som, cagr, sensitivity — each `K####` in the ledger with input claims.
- Derived claims for SAM, SOM, customer count, CAGR.
- Range table, triangulation verdict, field validation list (top 2–3 drivers, what to measure, needed precision).
- Charts `tam` and `tornado`. If triangulation is CHECK/DIVERGENT: `## Расхождение оценок` in the report.
- Gate statement: SAM vs threshold; every number with source and fact/estimate/assumption mark.

## Common errors

- Top-down only; «1% от огромного рынка» as SOM.
- CAGR taken from a free preview of a paid report (no method, inflated growth).
- Mixing years, currencies, nominal and real prices in one model.
- Global market ÷ country's share of GDP/population — demand structure differs by country.
- Money without the number of customers.
- Averaging divergent estimates instead of finding the broken assumption.
- Different market definitions in sizing and in the competitor analysis.
- Hand-computed numbers in the report with no `K####`.
- Treating sizing v1 as the decision number; it is a filter.

## References

- `references/sizing-input-examples.md` — JSON inputs for top_down, bottom_up, supply_side, triangulate, tam_sam_som, sensitivity (plus cagr), citing claims; chart JSON for tam and tornado.

## Sources

- User documents: `docs/sources/marketing-research-chain.md` (B5, «Рекомендации по кабинетному исследованию» good/bad practices, metrics table «Рынок»), `docs/sources/end-to-end-research.md` (Фаза 1 task 4, Фаза 3 task 4, «Top-down sizing как аргумент»).
- Registry and code: `methodology/registry/stages.yaml` (M-B5), `src/mros/calc/sizing.py` (input keys), `methodology/schemas/charts/tam.schema.json`, `tornado.schema.json`.
- Search-led cross-check and range presentation adapted (modified) from marketingskills `marketing-plan/references/market-sizing.md`, MIT, © 2025 Corey Haines; that file is adapted from a contribution by @imMamdouhaboammar (PR #418). Nuance: that reference illustrates SOM with a 1–2% capture rate; the user's methodology requires SOM from sales and channel capacity, which this skill follows.
