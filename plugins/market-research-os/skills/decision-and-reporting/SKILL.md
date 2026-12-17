---
name: decision-and-reporting
description: "Use when a phase ends and someone asks whether to go on, what the gate decision is, or what the final recommendation is: gate review against thresholds fixed up front, weighted scorecard, pre-mortem, go / pivot / kill decision, executive summary, then the PRD skeleton, story map and Now/Next/Later roadmap handoff. Триггеры: «принять решение», «гейт», «итоговый отчёт», «go или no-go». For the numbers behind it, see forecasting-and-economics."
metadata:
  version: 0.2.0
  stages: [M-D15, D8, F8, F0]
---

# Decision and reporting

## When to use
Any phase gate review, and the final decision + D8 handoff (M-D15, F8, G8).

## Rules
- Thresholds are those written in F0; never set or change one after seeing data. Sunk cost is no argument.
- Gate outcome is computed by `mros calc gate_check`; `gate.md` states the same outcome. `preliminary` only in field phases.
- The highest evidence level reached counts, not the number of weak signals; desk proxies (level ≤2) never pass a field gate.
- Auto-advance only on a clear `pass` AND a clean evidence audit (`stages/<F>/audit.json`) AND config autonomy. Never into a field phase (F2, F3, F5, F6), never at F8; otherwise `pending-human`.
- Devil's-advocate pass: «Что опровергнуто» never empty without saying what was checked.
- Every scorecard score rests on evidence from the listed phases; else GAP.
- The report gives a decision; every argument cites `[C…]`/`[K…]`; no facts or numbers absent from the ledger.

## Steps
CLI: `mros` = `${CLAUDE_PLUGIN_ROOT}/scripts/mros`, run from the project folder, full path each time. `mros calc <name> --example` prints a sample input.

1. `mros registry show <F>`; thresholds from workspace config.
2. `mros calc gate_check --in gate.json --ws <ws> --phase <F>` (unmeasured metric fails).
3. Write `stages/<F>/gate.md` from `methodology/templates/kits/gate-review.md`, labels exactly: `Ворота:`, `Что проверяли:`, section `Порог из Ф0 → факт` (table), `Максимальный уровень доказательств:`, `Что опровергнуто:`, `Исход:`, `Рекомендация:`, `Решение:` (advance | repeat | pivot | stop | pending-human), `Следующие гипотезы в работу:`.
4. Not auto-advancing: `mros state set <ws> --phase <F> --status GATE_PENDING`, `mros state event <ws> "<F> gate: …"`. Then `mros check <ws> --phase <F>`.
5. F8: `mros calc scorecard --in scorecard.json --ws <ws> --phase F8` (≥70 go, 50–69 go with conditions/pivot, <50 kill; Stop rules override); charts scorecard and evidence_ladder.
6. Compare with F0 / M-A1 criteria; Pre-mortem (Klein); decision go / go with conditions / pivot / kill with reversal conditions; confidence per brief question; 90-day metrics; backlog of open questions.
7. On go: PRD skeleton, story map, Now/Next/Later roadmap. Executive summary (Minto: conclusion → three arguments → data) in `final/executive-summary.md`.
8. G8: gate_check, `Решение: pending-human`, `mros check <ws> --phase F8 --strict`, `mros render <ws> --phase F8`, `mros state set <ws> --phase F8 --status GATE_PENDING`.

## Output
- Every phase: `gate.md` with all fields and a matching gate_check calc.
- F8: `report.md` with `## Решение`, scorecard, pre-mortem, decision + reversal conditions, 90-day metrics, backlog, handoff, executive summary. G8 met only with the cancelling conditions.

## References
- `references/procedure.md` — full procedure with examples — read when a step above is unclear or for edge cases.
- `references/gate-review-example.md` — read before writing your first gate.md or gate_check input.
- `references/metrics-glossary.md` — read when choosing 90-day metrics (NSM, AARRR, HEART).
