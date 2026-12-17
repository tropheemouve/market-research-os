---
name: segmentation-and-targeting
description: "Use when someone asks which customer groups to go after first, how to split a market by how people buy, or which segment is the beachhead. Validates segments with crosstabs, profiles and scores them, applies the Kotler check and GE-McKinsey matrix, and picks one primary segment plus one or two next. Cluster analysis is not computed here. Триггеры: «сегментация», «целевой сегмент», «с кого начать», «плацдарм». For measuring groups by questionnaire, see survey-design."
metadata:
  version: 0.2.0
  stages: [M-C9, F3]
---

# Segmentation and targeting

## When to use
M-C9 / F3: split the market by how groups buy, pick one beachhead plus 1–2 next segments. Gates: Kotler criteria (M-C9); beachhead + access channel (G3).

## Rules
- Segment on needs and behaviour first; demographics are weaker — "women 25–45" with no behavioural meaning is not a segment.
- B2B: Bonoma–Shapiro nesting, firmographics → operating characteristics → purchasing approach → situational factors → personal traits; stop at the deepest layer the data supports.
- Cluster analysis and latent class models are out of scope for the mros CLI: say so; define segments a priori and validate differences with `mros calc crosstab`. External clustering is ingested as a source, not a computed claim.
- Sizes in customers and money come from claims and calcs, never typed in. Unknown = GAP.
- Every attractiveness score cites `[C…]`/`[K…]`, else it is labelled an assumption. No hand-computed weighted totals as numbers.
- Subgroups <100 responses are flagged; <30 cannot carry a conclusion (±18–22 pp).
- One primary segment; taking all at once is the typical failure.

## Steps
CLI: `mros` = `${CLAUDE_PLUGIN_ROOT}/scripts/mros`, run from the project folder, full path each time. `mros calc <name> --example` prints a sample input.

1. `mros registry show M-C9` (and `F3`); load F1 candidates, F2 synthesis, survey data, M-B5 sizing claims.
2. Write the basis and why; list candidates with a defining rule.
3. Validate: `mros calc crosstab --in xt.json --ws <ws> --phase F3` (incidence, frequency, current solution, spend, channel); merge segments that do not differ.
4. Profile each with `references/segment-profile-template.md`; money size via `mros calc bottom_up --in seg.json --ws <ws> --phase F3`; save stable ones `mros kb put <file.json>`.
5. Score 1–5: size, growth, need acuity, ability to pay, channel access, competition (reverse), fit; weights written before scoring. Second axis: our strength.
6. GE-McKinsey matrix, chart `table_heat` (rows segments, columns criteria, conclusion title); placement is an ordinal assessment shown cell by cell.
7. Kotler check: measurable, substantial, accessible, differentiable, actionable; any fail = not the beachhead.
8. Beachhead: acute need, reachable channel, weak competitors; 1–2 next segments reusing product or channel; state what would switch the choice.
9. G3: `mros calc gate_check --in g3.json --ws <ws> --phase F3`, `mros check <ws> --phase F3`, `mros render <ws> --phase F3`.

## Output
Basis and method note (cluster / latent class not computed by the CLI); profiles; crosstab calcs; scoring with weights and evidence; `table_heat`; Kotler table; one primary segment + 1–2 next with rationale and access channel. F3 report: «Ключевые числа» / «Доказательства», «Пробелы и допущения», «Ворота»; F1 lists `## Сегменты-кандидаты`.

## References
- `references/procedure.md` — full procedure with examples — read when a step above is unclear or for edge cases.
- `references/segment-profile-template.md` — read when profiling, scoring, GE-McKinsey/Kotler, B2B nesting.
