# segmentation-and-targeting — full procedure (read on demand)


# Segmentation and targeting

## Purpose

Divide the market into groups that differ in how they buy and choose one beachhead where the team can become a noticeable player, plus 1–2 next segments, so effort is not spread thin. Gate (M-C9): segments pass Kotler's criteria; gate G3 adds that the beachhead is chosen and has an access channel.

## Core rules

- Base segments on needs and behaviour first — they predict purchase best. Demographics are simpler but weaker; "women 25–45" without behavioural meaning is not a segment.
- B2B: use the Bonoma–Shapiro nested approach, outer to inner: firmographics → operating characteristics → purchasing approach → situational factors → personal traits of the decision maker. Stop at the deepest layer the data supports.
- Method: segments defined a priori (from F1 candidates and F2 synthesis) or derived from data. Cluster analysis and latent class models are out of scope for the mros CLI: say so in the report, and define segments a priori, then validate that they differ using `mros calc crosstab` on survey data. If a statistician runs clustering outside the pipeline, ingest the result as a source and treat it as an input, not a computed claim.
- Segment sizes in customers and money come from claims and calcs (bottom_up, crosstab shares), never from estimates typed into the profile. Unknown = GAP.
- Every score in the attractiveness matrix cites evidence (`[C…]` or `[K…]`); a score without evidence is an assumption and is labelled as such.
- Subgroups under 100 responses are flagged; under 30 they cannot carry a conclusion (margin about ±18–22 pp).
- One primary segment. Trying to take all segments at once is the typical failure.

## Procedure

1. `mros registry show M-C9` (and `F3`). Load F1 candidate segments, F2 synthesis (JTBD, pains by segment), survey data from survey-design, sizing claims from M-B5.
2. Choose the segmentation basis and write why (needs/behaviour variables available, B2B nesting layers available). List the candidate segments with their defining rule (for example "retail, 1–5 staff, reconciles statements manually monthly").
3. Validate differences: `mros calc crosstab --in xt.json --ws <ws> --phase F3` for problem incidence, frequency band, current solution, spend band and channel by segment. Segments whose response patterns do not differ are merged.
4. Profile each segment with `references/segment-profile-template.md`: size in customers (registry/official counts or survey share × population via calcs), size in money (`mros calc bottom_up --in seg.json --ws <ws> --phase F3`), needs/JTBD, current solutions, spend, channels, willingness to pay (from pricing-research when available), decision maker and payer. Save stable segments to the KB as `segment` entities with `mros kb put <file.json>`.
5. Attractiveness scoring on 1–5 per criterion: size, growth, need acuity, ability to pay, channel access, competition intensity (reverse-scored), fit with our competences. Write weights before scoring. Our strength in the segment (team fit, existing access, product readiness) is the second axis.
6. GE-McKinsey matrix: attractiveness (high/medium/low) × our strength (high/medium/low). Chart `table_heat` with segments as rows and criteria as columns; title states the conclusion. The CLI has no generic weighted-sum calculator, so do not type a hand-computed weighted total into the report as a number: place segments on the matrix from the per-criterion scores and weights (ordinal judgement, shown cell by cell with evidence), and mark the placement as an assessment.
7. Kotler criteria check for each finalist: measurable, substantial (large enough), accessible, differentiable (responds differently), actionable. A segment failing any criterion cannot be the beachhead.
8. Beachhead choice: one segment where we can become a noticeable player — acute need, reachable channel, competitors weak there — plus 1–2 next segments that reuse the same product or channel. State what would make us switch the choice.
9. Gate G3 parts owned here: beachhead chosen and access channel named with evidence. Run `mros calc gate_check --in g3.json --ws <ws> --phase F3`, then `mros check <ws> --phase F3` and `mros render <ws> --phase F3`.

## Output contract

- Segmentation basis and method note (incl. "cluster analysis / latent class not computed by the CLI").
- Segment profiles table; crosstab calcs showing segments differ.
- Attractiveness scoring with weights and evidence per cell; GE-McKinsey `table_heat` chart.
- Kotler check table; primary segment + 1–2 next; beachhead rationale and access channel.
- In the F3 report: profiles and scoring in «Ключевые числа» / «Доказательства», assumptions and GAPs in «Пробелы и допущения», verdict in «Ворота». F1 reports list candidates under `## Сегменты-кандидаты` (pain hypothesis, approximate size, where to find people).

## Common errors

- "Women 25–45" with no behavioural meaning; segmenting by demographics only.
- Trying to take all segments at once; no explicit primary segment.
- Segments that do not differ in response (same pains, same channel, same WTP).
- Sizes typed in without claims; scores without evidence.
- Conclusions on subgroups of 20–30 respondents.
- Choosing the largest segment instead of the one where we can win and reach.

## References

- `references/segment-profile-template.md` — segment profile, scoring matrix, GE-McKinsey and Kotler templates, B2B nesting worksheet.

## Sources

- User documents: `docs/sources/marketing-research-chain.md` (C9, frameworks: Bonoma & Shapiro, GE-McKinsey, STP), `docs/sources/end-to-end-research.md` (Фаза 1 candidates, Фаза 3 scoring and beachhead).
- Market-sizing-per-segment ideas adapted (modified) from marketingskills `marketing-plan` references/market-sizing.md (adapted from a contribution by @imMamdouhaboammar, PR #418), MIT, © 2025 Corey Haines.
