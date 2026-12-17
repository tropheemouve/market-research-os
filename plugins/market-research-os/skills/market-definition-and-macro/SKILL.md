---
name: market-definition-and-macro
description: "Use when a research effort is starting or the market is fuzzy: someone asks what decision the research serves, where the market borders lie, what external risks, regulation and macro trends apply, or why now. Writes the decision brief, charter, hypotheses and thresholds, one market definition, PESTEL and a regulatory checklist. Триггеры: «границы рынка», «PESTEL», «регуляторика», «постановка исследования». For how big the market is, see market-sizing."
metadata:
  version: 0.2.0
  stages: [M-A1, M-A2, M-B3, F0, F1]
---

# Market definition and macro

## When to use
Block A (decision, brief, market borders) and M-B3 (external blockers, why now) in F0/F1. Errors here devalue sizing, competitors and the survey.

## Rules
- No decision, no research. Decision criteria and gate thresholds are written **before** data collection (F0).
- One market definition statement, used identically in sizing (M-B5), competitors (M-B6) and survey (M-C8).
- Substitutes include do nothing, Excel, manual work, DIY — usually the main competitor.
- Every PESTEL item and regulatory requirement is a claim with a verbatim quote from a stored snapshot (regulation: the act's text, not a blog). Unknown cost or timeline = GAP, never a guess.
- Trend vs fad needs a multi-year series (5-year search interest, volumes, investments, vacancies), not headlines.
- "No regulation found" is "not found in N sources checked", never a verdict of no regulation.
- Macro numbers carry year, currency, geo; conversions only via `mros calc`.

## Steps
CLI: `mros` = `${CLAUDE_PLUGIN_ROOT}/scripts/mros`, run from the project folder, full path each time. `mros calc <name> --example` prints a sample input.

1. M-A1/F0: decision in one sentence: «Решаем, запускать ли [продукт] для [клиенты] в [гео] до [дата] с бюджетом [N]». Tree: decision → 4–7 key questions → sub-questions → source. Hypothesis per question; yes/no thresholds and kill criteria up front.
2. Dummy tables: empty tables/charts of the final report; data that fits none is not collected.
3. F0 plan: methods, sample, budget, Ansoff entry type, hypothesis map (6 groups) prioritized via `mros calc assumption_map --in map.json --ws <ws> --phase F0`. Charter: `methodology/templates/kits/research-charter.md`; hypotheses: `methodology/templates/kits/hypothesis-test-card.md`.
4. M-A2: Abell (customers × job × technology), geo and horizon, Ansoff quadrant, Value chain (who supplies, sells, pays, uses, where margin settles), substitutes. Statement: «Рынок — это [клиенты], которые решают [задачу] с помощью [способы] в [гео]» + out of scope. Check source definitions against it.
5. M-B3: PESTEL, 3–5 items per factor with direction, strength 1–5, horizon and implication. Regulatory checklist with time and cost per item. Trend vs fad from 5-year series. Why now: one paragraph, every sentence cited. Macro: exchange rate, inflation, purchasing power.
6. Store via `mros source add …`, `mros claim add … --stage M-B3`; chart `stages/F1/data/pestel.json` (type `pestel`, conclusion title ≥3 words, `source_ids`).

## Output
- F0: charter (decision, Ansoff type, budget, questions, thresholds, kill criteria, roles), hypothesis backlog, assumption map `[K####]`, dummy tables.
- M-A2: definition statement, value-chain map, substitutes incl. do-nothing/DIY.
- M-B3: PESTEL chart, regulatory checklist (GAP where unknown), trend/fad verdicts, why-now paragraph, macro claims. Gates: brief ≤1 page; definition fixed; no blocking factor.

## References
- `references/procedure.md` — full procedure with examples — read when a step above is unclear or for edge cases.
- `references/pestel-template.md` — read when filling PESTEL, trend-vs-fad test or the chart JSON.
- `references/regulatory-checklist.md` — read when building the legal-start checklist.
