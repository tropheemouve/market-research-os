# market-definition-and-macro — full procedure (read on demand)


# Market definition and macro

## Purpose

Decide what question the research answers and where the market's borders are (block A), then find external blockers and the answer to "why now" (M-B3). A mistake here devalues everything downstream: sizing, competitors and the survey must all use the same definition.

## Core rules

- No decision, no research. "Изучить рынок" without a decision is the first typical error.
- Decision criteria and gate thresholds are written **before** data collection (F0). Criteria invented after results always pass.
- One market definition statement, used identically in sizing (M-B5), competitors (M-B6) and the survey (M-C8).
- Substitutes include "do nothing", Excel and manual work, DIY. They are usually the main competitor.
- Every PESTEL item and every regulatory requirement is a claim with a verbatim quote from a stored snapshot (regulation: the act's text, not a blog retelling). Unknown cost or timeline = GAP, never a guess.
- Trend vs fad needs a multi-year series (5-year Google Trends, search volumes, investments, vacancies), not a few headlines.
- "No regulation found" is "not found in N sources checked", never "unregulated".
- Macro numbers (rate, inflation, exchange rate) carry year, currency and geo; conversions go through `mros calc`.

## Procedure

### M-A1 / F0 — brief and question tree

1. Write the decision in one sentence: «Решаем, запускать ли [продукт] для [клиенты] в [гео] до [дата] с бюджетом [N]». If no decision changes with the result, say research is not needed.
2. Tree: decision → 4–7 key questions → sub-questions → data source per sub-question (desk / interview / survey / experiment).
3. Per question: a hypothesis and what would confirm or refute it.
4. Decision criteria up front: yes/no thresholds (e.g. SAM ≥ X, share of segment with the problem ≥ Y%, acceptable price ≥ Z). In F0 also kill criteria with numbers and thresholds for every gate.
5. Dummy tables: empty tables and charts of the final report. Data that fits no table is not collected.
6. Plan: methods, sample, timeline, budget, owners. F0 adds: Ansoff entry type, hypothesis map across six groups (customer and problem, value, willingness to pay, channel, economics, feasibility and team — usually 10–20 statements), prioritized by importance × evidence (`mros calc assumption_map --in map.json --ws <ws> --phase F0`), roles and rhythm.
7. Self-questions: which decision changes? what do we already know? what does an error cost and how much is reasonable to spend reducing it?
8. Artifact: one-page charter from `methodology/templates/kits/research-charter.md`; hypotheses on `methodology/templates/kits/hypothesis-test-card.md`.

### M-A2 — market boundaries (also F1 task 1)

1. Abell's three dimensions: which customer groups × which job/need × which technologies or ways.
2. Fix geography and time horizon.
3. Ansoff entry type: existing product → new market, new product → existing market, or diversification (riskiest quadrant: stricter gates, more checks).
4. Value chain: who supplies, who sells, who pays, who uses, where margin settles (feeds profit pools in industry-analysis).
5. Adjacent categories and substitutes, including do nothing, Excel, manual work, DIY / сделать самому.
6. Market definition statement: «Рынок — это [клиенты], которые решают [задачу] с помощью [способы] в [гео]». State what is out of scope.
7. Check definitions of sources against it: two agencies' "fitness market" can include gyms, equipment, apps, nutrition.

### M-B3 — macro environment and trends (F1 task 2)

1. PESTEL: per factor 3–5 items; each with direction (+/−), strength (1–5), horizon. Template: `references/pestel-template.md`. Every item ends with an implication for the decision.
2. Regulation separately: licences, certification, taxes, personal data, advertising and payment restrictions. Output: checklist «что нужно для легального старта» with time and cost per item (`references/regulatory-checklist.md`).
3. Trends: technological, behavioural, demographic. Separate trend (years) from fad (months) using a 5-year series of search interest, search volumes, investments, vacancies.
4. Why now: what changed in the last 1–3 years that makes the solution possible or necessary now — one paragraph, every sentence cited.
5. Macroeconomics: exchange rate, inflation, purchasing power — especially when costs and revenue are in different currencies.
6. Store sources and claims per research-protocol (`mros source add …`, `mros claim add … --stage M-B3`); write chart data `stages/F1/data/pestel.json` (type `pestel`, title = the conclusion in ≥3 words, `source_ids`).

## Gates

- **M-A1:** one-page brief, prioritized questions, decision criteria recorded before data collection.
- **M-A2:** definition fixed and used identically in sizing, competitor analysis and survey.
- **M-B3:** no blocking factor (ban, unattainable licence, falling demand); why now in one paragraph.
- **G0 (F0):** decision in one sentence, hypotheses prioritized, thresholds for all gates written with numbers.

## Output contract

- F0: charter (decision, Ansoff type, budget, 4–7 questions, gate thresholds, kill criteria, roles, rhythm), hypothesis backlog, assumption map calc `[K####]`, dummy tables list.
- F1 / M-A2: market definition statement, value-chain map, substitutes list with do-nothing/DIY.
- M-B3: PESTEL matrix (chart `pestel`), regulatory checklist with time & cost (GAP where unknown), trend map with trend/fad verdicts, why-now paragraph, macro claims.
- Digest per research-protocol; in the report these feed «Ответы на вопросы фазы», «Пробелы и допущения» and «Ворота».

## Common errors

- «Изучить рынок» with no decision; questions whose answers change nothing; criteria invented after results.
- Market too broad («рынок фитнеса» — a beautiful, useless number) or too narrow (substitutes lost); different boundaries in different sections.
- PESTEL as a box-ticking exercise with no implications.
- Confusing hype with a trend; citing one viral article as a trend.
- Regulatory checklist without time and cost, or built from blog retellings instead of the act.
- Forgetting the currency mismatch between costs and revenue.

## References

- `references/pestel-template.md` — PESTEL table, scoring scale, trend-vs-fad test, why-now pattern, chart JSON shape.
- `references/regulatory-checklist.md` — legal-start checklist with time and cost columns and evidence rules.

## Sources

- User documents: `docs/sources/marketing-research-chain.md` (A1, A2, B3; Frameworks table: Malhotra, Abell, Ansoff, PESTEL), `docs/sources/end-to-end-research.md` (Фаза 0, Фаза 1, Research charter template, «Пороги после данных»).
- Registry: `methodology/registry/stages.yaml` (M-A1, M-A2, M-B3), `methodology/registry/tracks.yaml` (F0, F1), `methodology/schemas/charts/pestel.schema.json`.
