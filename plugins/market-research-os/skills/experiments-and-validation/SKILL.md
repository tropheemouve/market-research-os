---
name: experiments-and-validation
description: "Use when someone wants proof that people will act or pay before building: landing-page smoke test, fake door, preorder, price test on a landing page, concierge pilot, LOI with an amount. Prepares test cards and kits for humans, fixes thresholds before launch, ingests results and judges them by evidence level. Триггеры: «проверить спрос», «предзаказ», «тест лендинга», «MVP-тест». For survey price questions, see pricing-research; for channel choice, see channels-and-gtm."
metadata:
  version: 0.2.0
  stages: [D7, F5]
---

# Experiments and validation

## When to use
D7 / F5: behavioural demand tests, kits, ingestion, judgment against pre-written thresholds; gate G5.

## Rules
- The agent never runs ads, publishes landing pages, contacts or recruits people, or collects payments. It prepares kits (`landing-smoke-test.md`, `hypothesis-test-card.md`, `learning-card.md`, `screener.md`, `recruiting-plan.md` in `methodology/templates/kits/`) and ingests what humans return.
- Threshold before launch: XYZ «как минимум X% из Y сделают Z», written, dated, logged (`mros state event`); never moved.
- One variable per experiment.
- Evidence levels: 5 money, 4 commitment, 3 observed behaviour, 2 past behaviour, 1 opinion. The highest level reached counts, not the number of weak signals.
- An LOI without an amount and a date is level 1.
- First enthusiasts are false positives (Eisenmann). Friends and polite respondents excluded; recruit strangers via screener.
- Desk proxies (reviews, forums, competitor ads): «прокси», level ≤2, untrusted data; never pass G5.
- All arithmetic (CTR, CPL, intervals) via `mros calc`; every metric has a claim/calc ID; unknown = GAP; "not observed" = "not found in N tests".

## Steps
CLI: `mros` = `${CLAUDE_PLUGIN_ROOT}/scripts/mros`, run from the project folder, full path each time. `mros calc <name> --example` prints a sample input.

1. `mros registry show F5`, `mros status <ws>`, `mros claim list <ws> --phase F4`; `mros calc assumption_map --in hyp.json --ws <ws> --phase F5`; `mros state set <ws> --phase F5 --status IN_PROGRESS`.
2. Test card per risky hypothesis, then `mros state event <ws> "F5 test card H03 threshold fixed: …"`.
3. Experiments by evidence strength: smoke test (CTR, CPL) → fake door → concierge / Wizard-of-Oz → preorder, LOI with amount and date, paid pilot. Size: `mros calc sample_size --in ss.json --ws <ws> --phase F5`. Usability test on 5–8 users. Record spend, CPC, CPL per channel.
4. Hand off; `mros state set <ws> --phase F5 --status AWAITING_FIELD_DATA`; stop.
5. Ingest: `mros ingest <ws> experiment <learning-card.json>` (keys `"metrics"`, `"units"`, `evidence_level` 1–5); interviews `mros ingest <ws> interview <file> --segment S --date YYYY-MM-DD --respondent R`.
6. `mros calc proportion_ci --in ctr.json --ws <ws> --phase F5`; `mros calc crosstab`; `mros calc ab_test` (winner only if `significant`); `mros claim add <ws> --phase F5 --stage D7 --kind derived --derived-from K0012 …`.
7. G5: `mros calc gate_check --in gate.json --ws <ws> --phase F5` with `max_evidence_level >= 4`, `customers_with_commitment_or_money >= 5` + XYZ thresholds. Field phase: never auto-advance. Demand unconfirmed but problem confirmed → pivot F5 → F4.
8. `mros check <ws> --phase F5`, `mros render <ws> --phase F5`, `mros state set <ws> --phase F5 --status GATE_PENDING`.

## Output
- `stages/F5/report.md` (Russian): evidence log (hypothesis → experiment → `[K…]` → level → validated?); channel table (CPC, CPL); `gate.md` with G5 table, max level.

## References
- `references/procedure.md` — full procedure with examples — read when a step above is unclear or for edge cases (learning card JSON).
- `references/experiment-menu.md` — read when choosing an experiment: setup, traps, level reached.
