---
name: forecasting-and-economics
description: "Use when someone asks whether the business model works: unit economics, LTV and CAC payback, a demand or revenue forecast, break-even, pessimistic and optimistic scenarios, or which assumption breaks the model. Runs deterministic calculators with every parameter marked measured, estimated or assumed. Триггеры: «юнит-экономика», «прогноз продаж», «точка безубыточности», «сценарии». For market size, see market-sizing; for measuring CAC per channel, see channels-and-gtm."
metadata:
  version: 0.2.0
  stages: [M-D13, F7]
---

# Forecasting and economics

## When to use
M-D13 / F7: put measured parameters into a forecast model and unit economics; gate G7.

## Rules
- Every number from `mros calc`, never multiplied by hand. Inputs cite claims (`{"value": 0.042, "claim": "C0051"}`); results are `--kind derived` claims `--derived-from K…`.
- Mark every parameter measured / estimated / assumed (no data → `--kind assumption`); the report lists all three groups.
- Retention is rarely measured pre-launch: `"retention_measured": false`, churn as explicit assumption, LTV labelled «при неизмеренном удержании».
- Never invent p or q: Bass needs an analogue stored as a kb benchmark with sources; none → no Bass, or GAP.
- Scenarios differ in 3–4 key assumptions with reasons, never a uniform uplift; treat `mros calc scenarios` warnings as errors.
- CAC per channel from real tests; never the same conversion in every channel. No hockey stick without growth mechanics.
- Orientation (subscriptions): LTV/CAC ≥ 3, CAC payback ≤ 12–18 months; not a pass alone — the gate also needs the F0 criteria. Report payback per plan or cohort where plans differ.
- Decision-critical inputs: ≥2 independent sources or `--confidence low` "single-source". Snippets are leads only; benchmarks are fetched and quoted.

## Steps
CLI: `mros` = `${CLAUDE_PLUGIN_ROOT}/scripts/mros`, run from the project folder, full path each time. `mros calc <name> --example` prints a sample input.

1. `mros registry show F7`, `mros status <ws>`, `mros claim list <ws> --phase F5` / `--phase F6` / `--critical`; parameter table; `mros state set <ws> --phase F7 --status IN_PROGRESS`.
2. Model: `mros calc atar` (new product, existing category) / `mros calc bass` (new category) / `mros calc cohort_forecast` (subscriptions), each `--in <file>.json --ws <ws> --phase F7`; say why it fits.
3. Bass inputs: `mros kb search "bass diffusion <category>"`, `mros kb get benchmark <slug>`, `mros kb import <ws> benchmark <slug>`.
4. `mros calc unit_economics --in ue-<channel>.json --ws <ws> --phase F7` per channel; keep RETENTION_ASSUMED visible.
5. `mros calc scenarios --in scen.json --ws <ws> --phase F7` (pessimistic / base / optimistic).
6. `mros calc sensitivity --in sens.json --ws <ws> --phase F7` → tornado; name the 2–3 parameters that break the model.
7. `mros calc breakeven --in be.json --ws <ws> --phase F7`; investment and time to the next milestone.
8. `mros calc gate_check --in gate.json --ws <ws> --phase F7`; `mros check <ws> --phase F7`, `mros render <ws> --phase F7`, `mros state set <ws> --phase F7 --status GATE_PENDING`.

## Output
- `stages/F7/report.md` (Russian): «Ключевые числа» (CAC per channel, LTV, LTV/CAC, payback, breakeven, each `[K…]`), parameter table with marks, scenario and tornado charts, investment to next milestone, year-one marketing budget.
- G7 met only if base meets F0 criteria and pessimistic needs no money the company lacks.

## References
- `references/procedure.md` — full procedure with examples — read when a step above is unclear or for edge cases.
- `references/model-input-examples.md` — read when writing calc input JSON (atar, bass, cohort_forecast, unit_economics, scenarios, sensitivity, breakeven).
