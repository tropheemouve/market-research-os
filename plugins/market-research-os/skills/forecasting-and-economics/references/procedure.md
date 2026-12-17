# forecasting-and-economics — full procedure (read on demand)


# Forecasting and economics

## Purpose
Put the measured parameters from earlier phases into a model and see whether the money works in realistic scenarios. Serves M-D13 (demand forecast and marketing economics) and F7 (economics and forecast, gate G7: the base scenario meets the F0 criteria and the pessimistic one needs no money the company does not have).

## Core rules
- Every number comes from `mros calc`; the agent never multiplies by hand. Inputs cite claims (`{"value": 0.042, "claim": "C0051"}`) so results keep provenance; derived results become `--kind derived` claims with `--derived-from K…`.
- Every parameter carries a mark: measured (F5/F6 tests, F3 survey), estimated (desk sources with quotes), or assumed (no data — `--kind assumption`). The report lists all three groups.
- Retention is usually not measured before launch. Pass `"retention_measured": false` and state the churn/lifetime as an explicit assumption; LTV built on it is labelled «при неизмеренном удержании».
- Bass p and q come from analogous categories stored as kb benchmark entities with sources (`mros kb search`, `mros kb get benchmark <slug>`). Never invent p or q; if no analogue is found, Bass is not used or p/q are a GAP.
- Scenarios differ in 3–4 key assumptions with reasons, not by a uniform percentage on top. `mros calc scenarios` warns on uniform uplift and on the wrong number of overrides — treat those warnings as errors.
- CAC per channel from real tests; never one conversion rate for every channel.
- The docs' guidance for subscription models: LTV/CAC ≥ 3 and CAC payback ≤ 12–18 months. They are orientation points, not a pass by themselves; the gate also needs the F0 criteria. Note: marketingskills' payback-period guidance criticises blended LTV:CAC; keep the user's ratio as the gate metric and additionally report payback per plan or cohort where plans differ.
- Decision-critical inputs need ≥2 independent sources or `--confidence low` with a "single-source" note. Desk benchmarks are fetched, stored and quoted; snippets are leads only.

## Procedure
1. Context: `mros registry show F7` (and `M-D13`), `mros status <ws>`, `mros claim list <ws> --phase F5` and `--phase F6`, `mros claim list <ws> --critical`. Build the parameter table: name, value, unit, claim, mark (measured / estimated / assumed), source stage (C8–C12, F3–F6). `mros state set <ws> --phase F7 --status IN_PROGRESS`.
2. Choose the model:
   - ATAR — new product in an existing category: sales = target market × awareness × availability × trial × repeat × frequency × price. `mros calc atar --in atar.json --ws <ws> --phase F7`.
   - Bass diffusion — a fundamentally new category: p (innovation) and q (imitation) from an analogous category's kb benchmark entity; m from sizing. `mros calc bass --in bass.json --ws <ws> --phase F7`.
   - Cohort forecast — subscriptions: acquisition by channel × retention by month × ARPU. `mros calc cohort_forecast --in cohort.json --ws <ws> --phase F7`.
   Write why the model fits; input shapes are in `references/model-input-examples.md`.
3. For Bass: `mros kb search "bass diffusion <analogous category>"`, then `mros kb get benchmark <slug>` and `mros kb import <ws> benchmark <slug>`. If the benchmark is missing, research it (fetch → `mros source add` → `mros claim add --quote`), then `mros kb put <file.json>` with sources. No source → no Bass.
4. Unit economics per channel: `mros calc unit_economics --in ue-<channel>.json --ws <ws> --phase F7` with `marketing_spend` and `new_customers` (or `cac`), `arpu`, `gross_margin`, `monthly_churn` or `lifetime_months`, `retention_measured`. Outputs: CAC, LTV, LTV/CAC, CAC payback (months). Keep the RETENTION_ASSUMED warning visible in the report.
5. Three scenarios: `mros calc scenarios --in scen.json --ws <ws> --phase F7` with `target` (atar / bass / cohort_forecast / unit_economics), `base` and `scenarios` {pessimistic, base, optimistic}; each non-base scenario overrides 3–4 named assumptions with reasons (e.g. channel CPL, trial rate, churn, price). Chart: `chart` block, `data: data/scenarios-f7.json`, type scenarios, title = conclusion.
6. Sensitivity: `mros calc sensitivity --in sens.json --ws <ws> --phase F7` (`target`, `base`, `output`, `vary` {param: [low, high]}). Low/high are realistic deviations with a basis, not ±X% everywhere. Chart: `data: data/tornado-f7.json`, type tornado. Name the 2–3 parameters that break the model.
7. Breakeven: `mros calc breakeven --in be.json --ws <ws> --phase F7` (`target`, `base`, `variable`, `output`, `target_value`, `bounds`) — e.g. the churn at which LTV/CAC falls to 3, or the CPL at which payback exceeds 18 months. NO_ROOT_IN_BOUNDS means widen the bounds or report that the threshold is not reachable.
8. Investment to the next milestone: money and time to breakeven or to the point where retention data appears (first cohorts), from the scenario outputs; marketing budget for year one.
9. Gate G7: `mros calc gate_check --in gate.json --ws <ws> --phase F7` with config thresholds (`ltv_to_cac >= 3`, `cac_payback_months <= 18`, plus the F0 criteria); pass the measured values with their calc refs. Write the report and `gate.md` per decision-and-reporting.
10. `mros check <ws> --phase F7`, fix errors, `mros render <ws> --phase F7`, `mros state set <ws> --phase F7 --status GATE_PENDING`.

## Output contract
- `stages/F7/report.md` (Russian), required sections, one coverage row per F7 task.
- «Ключевые числа»: CAC per channel, LTV, LTV/CAC, payback, breakeven values — each `[K…]`.
- Parameter table with measured / estimated / assumed marks; retention assumption explicit.
- Charts: scenarios and tornado, titles stating the conclusion.
- Scenario table: the 3–4 assumptions that differ and why; 1–3 year horizon.
- Investment to next milestone; first-year marketing budget handed to channels-and-gtm.
- G7 met only if the base scenario meets the F0 criteria and the pessimistic one requires no money the company does not have.

## Common errors
- Hockey stick with no growth mechanics (doc's typical error): every growth step must point to a channel, conversion or diffusion parameter.
- The same conversion in every channel (doc's typical error).
- LTV with unmeasured retention presented as fact (doc's typical error).
- Scenarios as base ± a flat percentage.
- Bass coefficients invented or copied without a stored source.
- Sensitivity ranges that are symmetric guesses rather than realistic deviations.
- Top-down "1% of the market" used as the sales forecast.

## References
- `references/model-input-examples.md` — JSON input shapes for atar, bass, cohort_forecast, unit_economics, scenarios, sensitivity, breakeven.

## Sources
- User methodology: `docs/sources/marketing-research-chain.md` (D13, «Привлечение и экономика», Frameworks), `docs/sources/end-to-end-research.md` (Фаза 7), `docs/sources/basic-theory.md` (Business Metrics: LTV, CAC), `methodology/registry/stages.yaml`.
- Crawford; Lehmann & Winer (ATAR); Frank Bass (diffusion model).
- Payback-per-plan nuance paraphrased from marketingskills `ads/references/payback-period.md` (MIT, © 2025 Corey Haines).
