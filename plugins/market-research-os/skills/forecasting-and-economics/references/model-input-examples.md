# Model input examples

Shapes only. The numbers are placeholders that show the format; every real value must cite a claim (`{"value": …, "claim": "C…"}`) or be registered first as `--kind assumption`. Shares are fractions 0–1. Run each with `mros calc <name> --in <file>.json --ws <ws> --phase F7`.

## atar
```json
{"target_market": {"value": 120000, "claim": "C0040"},
 "awareness": {"value": 0.20, "claim": "C0061"},
 "availability": {"value": 0.50, "claim": "C0062"},
 "trial": {"value": 0.10, "claim": "C0063"},
 "repeat": {"value": 0.40, "claim": "C0064"},
 "frequency": {"value": 4, "claim": "C0065"},
 "price": {"value": 2500, "claim": "C0066"}}
```
Outputs: aware, available, triers, repeaters, units, revenue.

## bass
```json
{"p": {"value": 0.01, "claim": "C0070"},
 "q": {"value": 0.30, "claim": "C0071"},
 "m": {"value": 50000, "claim": "C0045"},
 "periods": 10}
```
p and q must come from a kb benchmark entity for an analogous category (claims C0070/C0071 quote that source). Outputs: per-period new and cumulative adopters, peak period.

## cohort_forecast
```json
{"months": 24,
 "acquisition": {"search_ads": [40, 50, 60], "partners": 15},
 "retention": [1.0, 0.70, 0.60, 0.55, 0.52, 0.50],
 "arpu": {"value": 1990, "claim": "C0080"},
 "retention_measured": false}
```
Acquisition per channel: a constant or a monthly list (the last value repeats). Retention by cohort age; the last value repeats. `retention_measured: false` emits RETENTION_ASSUMED — keep it in the report.

## unit_economics (one file per channel)
```json
{"marketing_spend": {"value": 90000, "claim": "C0090"},
 "new_customers": {"value": 12, "claim": "C0091"},
 "arpu": {"value": 1990, "claim": "C0080"},
 "gross_margin": {"value": 0.70, "claim": "C0092"},
 "monthly_churn": 0.06,
 "retention_measured": false}
```
Alternatives: `cac` directly instead of spend/customers; `lifetime_months` instead of `monthly_churn`. Outputs: cac, ltv, ltv_to_cac, cac_payback_months, ltv_minus_cac, lifetime_months.

## scenarios
```json
{"target": "unit_economics",
 "base": {"marketing_spend": 90000, "new_customers": 12, "arpu": 1990, "gross_margin": 0.70,
          "monthly_churn": 0.06, "retention_measured": false},
 "scenarios": {
   "pessimistic": {"new_customers": 8, "monthly_churn": 0.09, "arpu": 1790},
   "base": {},
   "optimistic": {"new_customers": 15, "monthly_churn": 0.045, "gross_margin": 0.75}}}
```
Each non-base scenario changes 3–4 named assumptions, each with a reason in the report. Warnings SCENARIO_ASSUMPTION_COUNT and UNIFORM_UPLIFT_SCENARIO must be fixed, not ignored.

## sensitivity
```json
{"target": "unit_economics",
 "base": {"marketing_spend": 90000, "new_customers": 12, "arpu": 1990, "gross_margin": 0.70,
          "monthly_churn": 0.06, "retention_measured": false},
 "output": "ltv_to_cac",
 "vary": {"monthly_churn": [0.04, 0.10], "new_customers": [8, 15], "arpu": [1790, 2290], "gross_margin": [0.60, 0.75]}}
```
Low/high = realistic deviations with a basis (test intervals, competitor range). Output feeds the tornado chart.

## breakeven
```json
{"target": "unit_economics",
 "base": {"marketing_spend": 90000, "new_customers": 12, "arpu": 1990, "gross_margin": 0.70,
          "monthly_churn": 0.06, "retention_measured": false},
 "variable": "monthly_churn",
 "output": "ltv_to_cac",
 "target_value": 3,
 "bounds": [0.01, 0.30]}
```
Reads: "the churn at which LTV/CAC falls to 3". NO_ROOT_IN_BOUNDS → widen the bounds or report that the threshold is not reachable in the realistic range.

## gate_check (G7)
```json
{"gate": "G7",
 "thresholds": [{"metric": "ltv_to_cac", "op": ">=", "value": 3},
                {"metric": "cac_payback_months", "op": "<=", "value": 18}],
 "measured": {"ltv_to_cac": {"value": 3.4, "ref": "K0021", "evidence_level": 3},
              "cac_payback_months": {"value": 11.2, "ref": "K0021", "evidence_level": 3}}}
```
Thresholds come from the workspace config (set in F0), never edited after the data.
