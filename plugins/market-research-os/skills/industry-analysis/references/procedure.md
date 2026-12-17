# industry-analysis — full procedure (read on demand)


# Industry analysis

## Purpose

Judge the industry's structure: can anyone make money here, where does the margin settle, which 3–5 conditions you must meet to survive, and do we have a way to meet them. Output feeds the F1 gate and the scorecard criteria «Конкурентная интенсивность» and «Соответствие команде и активам».

## Core rules

- **No force rated on gut feeling.** Each of the five forces gets a rating (low / medium / high) **and** the mandatory facts from `references/five-forces-fact-checklist.md`, each a claim with a verbatim quote. A force with no facts is rated `GAP`, not "medium".
- **Platforms and intermediaries are suppliers** — app stores, marketplaces, aggregators, classifieds, distributors — and often the strongest. Always look for the intermediary that takes the margin (commission, listing fee, ranking rules).
- Player economics come from filings, interviews and vacancies — never from "typical industry margins" in memory. Legal-entity revenue ≠ revenue in your segment: note the mismatch.
- Decision-critical facts (e.g. intermediary commission, concentration of the top players) need ≥2 independent sources or `--confidence low` with "single-source".
- Expert interviews are a human task. The agent prepares the guide and the recruiting list; it never conducts, simulates or invents expert answers.
- Expert opinion is level 1–2; a former employee describing what the company did is past behaviour (level 2) about the company, not about customers.
- Every ratio (concentration share, margin %) is computed with `mros calc`; the agent does not divide numbers by hand.

## Procedure

1. Load inputs: market definition and value chain (M-A2), PESTEL (M-B3). `mros registry show M-B4`; `mros kb search "<industry>"`.
2. **Five forces** (task 1). For each force collect the mandatory facts (checklist), store sources and claims (`mros claim add <ws> --phase F1 --stage M-B4 …`), then rate:
   - Rivalry intensity — number and concentration of players, growth rate, price wars, exit barriers.
   - Threat of new entrants — entry barriers: capital, licences, scale, brand, access to channels.
   - Buyer power — buyer concentration, switching cost, price sensitivity, backward integration.
   - Supplier power — supplier concentration, unique inputs; **platforms and intermediaries** as suppliers of demand.
   - Threat of substitutes — other ways to do the job, including do nothing / DIY / Excel.
   The rating rationale cites the claims: "высокая: <факт> [C0051], <факт> [C0052]".
3. **Life-cycle stage** (task 2): emergence, growth, maturity, decline — from the market series (CAGR via `mros calc cagr …`), entry/exit of players, price trend, standardization. Implication: in growth you win by capture, in maturity by taking share.
4. **Profit pools** (task 3): along the value chain from M-A2, where margin settles — per link, revenue and margin from filings or GAP. State which link we would occupy and who sits next to us taking margin.
5. **KSF** (task 4): 3–5 conditions without which you cannot survive (licence, distribution, price, speed, trust…). Each KSF cites evidence (how leaders win, why players exit). Then: do we have a way to meet each one? (yes / partly / no + reason).
6. **Player economics** (task 5): for 3–5 representative players — gross margin, cost structure, average ticket, deal cycle — from annual reports, ГИР БО/filings, investor presentations, vacancies (roles, salaries, team growth), pricing pages. Missing values stay GAP.
7. **Expert interviews** (task 6, human): 3–5 interviews with former employees of players, consultants, suppliers. Prepare a recruiting list (roles, where to find them) and adapt `methodology/templates/kits/interview-guide-expert.md` to the open questions (forces with GAP, margin per link, KSF). Put the task in the digest `next_inputs`; set phase status `AWAITING_FIELD_DATA` only if the orchestrator asks (`mros state set <ws> --phase F1 --status AWAITING_FIELD_DATA`). Transcripts arrive via `mros ingest <ws> interview <file> --segment expert --date YYYY-MM-DD --respondent R`.
8. **Chart:** write `stages/F1/data/five_forces.json` (type `five_forces`; per force `name`, `level`, `facts` = number of supporting claims, `note`; title = the conclusion, ≥3 words; `source_ids`). Embed it in the report with a `chart` block `data: data/five_forces.json`.
9. Digest per research-protocol; the report states the gate verdict with evidence.

## Gate

M-B4: in the industry you can make money, KSF are clear, and we have a way to meet them. D2: competitive landscape, market map and TAM/SAM/SOM are ready (the last via market-sizing).

## Output contract

| Artifact | Content |
|---|---|
| Five-forces assessment | Per force: rating, 2+ fact claims, rationale; GAP where facts are missing; chart `five_forces` |
| Intermediaries | List of platforms/intermediaries in the chain with their take (commission, fees) and dependency |
| Life-cycle stage | Stage + evidence + implication (capture vs share-taking) |
| Margin map (profit pools) | Per value-chain link: who, margin evidence, our position |
| KSF | 3–5 factors with evidence and "can we meet it" |
| Player economics | Table per player: gross margin, cost structure, ticket, deal cycle, source claims |
| Expert interviews | Guide + recruiting list as a human task; findings only after ingest |

## Common errors

- Rating forces on feelings; ratings with no facts behind them.
- Missing the intermediary that takes the margin (marketplace commission, app-store fee, aggregator ranking).
- Treating "no direct competitors" as low rivalry while ignoring substitutes and do-nothing.
- Using a company's total legal-entity revenue as its revenue in our segment.
- Copying a "typical margin" from an article with no method.
- Writing expert opinions that were never collected.
- KSF lists of 10 generic items ("quality, service, price") with no evidence.

## References

- `references/five-forces-fact-checklist.md` — mandatory facts per force, sources to find them, rating rules, chart JSON.

## Sources

- User documents: `docs/sources/marketing-research-chain.md` (B4; Frameworks: Porter Five Forces, Gadiesh & Gilbert profit pools), `docs/sources/end-to-end-research.md` (Фаза 1, Scorecard решения), `docs/sources/basic-theory.md` (Discovery stage 2).
- Registry: `methodology/registry/stages.yaml` (M-B4, D2), `methodology/schemas/charts/five_forces.schema.json`.
