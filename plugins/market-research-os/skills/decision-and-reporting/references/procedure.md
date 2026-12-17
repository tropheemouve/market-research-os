# decision-and-reporting — full procedure (read on demand)


# Decision and reporting

## Purpose
Close every phase with a gate review that compares the thresholds written in F0 with the facts, and close the research with one recorded decision plus the conditions that would reverse it. Serves the gate procedure for all phases (thresholds come from F0), M-D15 (report and decision), D8 (backlog and roadmap) and F8 (decision and handoff to delivery, gate G8: the decision is recorded together with the conditions that cancel it).

## Core rules
- Thresholds are the ones written in F0 (workspace config `gates.thresholds`, research charter). Never set or change a threshold after seeing the data; criteria invented after the result always pass.
- The gate outcome is computed, not judged: `mros calc gate_check` decides pass / borderline / fail; `gate.md` must state the same outcome (`mros check` flags GATE_OUTCOME_MISMATCH). A field phase may say `preliminary` while field data is pending.
- The highest evidence level reached counts, not the number of weak signals. Desk proxies (level ≤2, «прокси») never pass a field gate.
- Autonomy: auto-advance only when the outcome is a clear `pass` AND the evidence audit is clean (`stages/<F>/audit.json` covers every critical claim, none unsupported or contradicted without resolution) AND config autonomy allows it. Never auto-advance into a field phase (registry autonomy field or hybrid — F2, F3, F5, F6) and never at F8. Otherwise the decision is `pending-human`.
- Sunk cost is not an argument: "we already spent two months" never passes a gate.
- Confirmation bias: the gate review includes a devil's-advocate pass that searches for refutations; «Что опровергнуто» is never empty without saying what was checked.
- Every scorecard score rests on evidence from the phases the registry lists for that criterion; a score without evidence is a GAP.
- The final report gives a decision, not "everything is interesting". Every argument cites `[C…]`/`[K…]`; no new facts or numbers appear in the report that are not in the ledger.

## Procedure

### A. Gate review (every phase)
1. `mros registry show <F>` for the gate text and thresholds; read the thresholds for this gate from the workspace config.
2. Build the input: `{"gate": "G5", "thresholds": [{"metric": …, "op": ">=", "value": …, "required_level": 4}], "measured": {"metric": {"value": …, "ref": "K0012", "evidence_level": 4}}}` and run `mros calc gate_check --in gate.json --ws <ws> --phase <F>`. A metric with no measurement fails as "not measured".
3. Write `stages/<F>/gate.md` from `methodology/templates/kits/gate-review.md` with these fields (labels exactly):
   - `Ворота:` gate ID and its criterion text
   - `Что проверяли:` hypotheses and tests
   - section `Порог из Ф0 → факт` — table `| Метрика | Порог | Факт | Уровень | Ссылка | Исход |` from the calc rows
   - `Максимальный уровень доказательств:` 1–5 and what reached it
   - `Что опровергнуто:` refuted hypotheses, or what was checked and not refuted
   - `Исход:` pass | borderline | fail | preliminary (equals the calc, `preliminary` only in field phases)
   - `Рекомендация:` the agent's recommendation with reasoning
   - `Решение:` advance | repeat | pivot | stop | pending-human
   - `Следующие гипотезы в работу:` what the next phase tests first
4. Apply the autonomy rule. If not auto-advancing: `mros state set <ws> --phase <F> --status GATE_PENDING` and `mros state event <ws> "<F> gate: outcome X, awaiting human decision"`. Return rules: F5 demand not confirmed with the problem confirmed → pivot to F4.
5. `mros check <ws> --phase <F>` must pass (gate fields, outcome match, audit coverage) before reporting the gate.

### B. Decision (F8, M-D15)
6. Scorecard: fill the 10 criteria (weights, anchors 1/3/5 in `methodology/registry/scorecard.yaml`) with evidence refs, then `mros calc scorecard --in scorecard.json --ws <ws> --phase F8` (`scores` {criterion_id: {score, evidence: [...]}}, `phases_completed`, optional `economics_fix_path`). Total = Σ(weight × score) / 5; ≥70 go, 50–69 go with conditions or pivot, <50 kill (thresholds are indicative; calibrate on the first 2–3 directions). Stop rules override the total: demand evidence = 1 after F5; regulatory risk = 1; unit economics = 1 with no path to fix. Chart: `chart` block, `data: data/scorecard-f8.json`, type scorecard.
7. Evidence ladder: chart of the maximum level reached per key hypothesis, `data: data/evidence-ladder-f8.json`, type evidence_ladder.
8. Compare with the F0 / M-A1 decision criteria and kill criteria line by line.
9. Pre-mortem (Klein): «Прошёл год, направление провалилось — почему?». List failure stories, map each to a risk, an early signal and a pre-launch action.
10. Decision: go / go with conditions (name the conditions) / pivot (what exactly changes and which phase we return to) / kill. Record the conditions that would reverse it.
11. Answer every brief question with a confidence level (high / medium / low) and its basis (evidence level, number of independent sources, measured vs assumed).
12. 90-day metrics that confirm or revert the decision: metric, threshold, date, source of the measurement (see `references/metrics-glossary.md` for NSM, input metrics, AARRR, HEART).
13. Backlog of open questions: what could not be measured, why, how and when to check it after launch.
14. On go — D8 handoff: PRD skeleton (problem with evidence, goals and non-goals, target segment, user stories, must-be requirements from Kano, success metrics, open questions), story map (backbone of user activities → walking skeleton → releases, after Patton), Now/Next/Later roadmap built on outcomes; plus the GTM and first-90-days plan from channels-and-gtm.
15. Executive summary by the Minto pyramid in `final/executive-summary.md`: one-sentence conclusion → three arguments → data under each (`[C…]`/`[K…]`), one page. F8 `report.md` also contains `## Решение`.
16. Gate G8: `mros calc gate_check --in gate.json --ws <ws> --phase F8`, `gate.md` with `Решение: pending-human` (F8 never auto-advances), `mros check <ws> --phase F8 --strict`, `mros render <ws> --phase F8`, `mros state set <ws> --phase F8 --status GATE_PENDING`.

## Output contract
- Every phase: `stages/<F>/gate.md` with all fields above and a registered gate_check calc whose outcome matches.
- F8: `stages/F8/report.md` (required sections + `## Решение`), scorecard `[K…]` with chart, evidence-ladder chart, pre-mortem, decision with reversal conditions, confidence per brief question, 90-day metrics, open-question backlog, PRD skeleton, story map, Now/Next/Later, `final/executive-summary.md`.
- G8 met only when the decision is written together with the conditions that cancel it.

## Common errors
- An 80-page report with no conclusion (doc's typical error).
- «Всё интересно» instead of a decision (doc's typical error).
- Thresholds set after the data; sunk-cost reasoning at a gate.
- gate.md outcome that disagrees with the gate_check calc.
- Auto-advancing into a field phase or past F8.
- Scorecard scores without evidence from the listed phases.
- Pivot without saying what changes and which phase we return to.
- Go without metrics that would reverse it in 90 days.

## References
- `references/gate-review-example.md` — a filled gate.md (synthetic example) and the gate_check input that produced it.
- `references/metrics-glossary.md` — NSM steps, input metrics, business / customer / product / qualitative metrics, AARRR, HEART.

## Sources
- User methodology: `docs/sources/end-to-end-research.md` (Фаза 0 thresholds, Фаза 8, Scorecard решения, Иерархия доказательств, Ревью ворот, Ловушки), `docs/sources/marketing-research-chain.md` (D15, Frameworks), `docs/sources/basic-theory.md` (Discovery stage 8, Metrics), `methodology/registry/scorecard.yaml`, `methodology/registry/report-structure.yaml`.
- Barbara Minto (pyramid principle); Gary Klein (pre-mortem); Jeff Patton (story mapping); Now/Next/Later roadmap.
- PRD skeleton adapted (modified) from the product-management plugin `write-spec` skill, Anthropic, Apache-2.0; Now/Next/Later framing adapted (modified) from its `roadmap-update` skill, Anthropic, Apache-2.0.
