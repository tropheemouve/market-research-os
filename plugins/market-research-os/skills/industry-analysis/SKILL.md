---
name: industry-analysis
description: "Use when someone asks whether money can be made in an industry, who takes the margin, how strong the competitive forces are, or what you must be good at to win. Gives five forces backed by cited facts, life-cycle stage, profit pools, key success factors and player economics. Триггеры: «пять сил Портера», «привлекательность отрасли», «где маржа», «ключевые факторы успеха». For individual competitors, see competitive-analysis; for market size, see market-sizing."
metadata:
  version: 0.2.0
  stages: [M-B4, D2, F1]
---

# Industry analysis

## When to use
M-B4 / D2 / F1 task 3: can anyone make money here, where margin settles, which 3–5 KSF you must meet and can we meet them.

## Rules
- No force rated on gut feeling: rating low / medium / high **and** the mandatory facts from `references/five-forces-fact-checklist.md`, each a claim with a verbatim quote. A force with no facts is `GAP`, not "medium".
- Platforms and intermediaries are suppliers (app stores, marketplaces, aggregators, distributors) — find the one taking the margin.
- Player economics from filings, interviews, vacancies — never "typical margins" from memory. Legal-entity revenue ≠ segment revenue.
- Decision-critical facts (commission, top-player concentration) need ≥2 independent sources or `--confidence low` + "single-source".
- Expert interviews are a human task: the agent prepares guide and recruiting list; it never conducts, simulates or fabricates expert answers.
- Expert opinion is level 1–2; an ex-employee on what the company did is level 2 about the company, not customers.
- Every ratio (share, margin %) via `mros calc`; no hand division.

## Steps
CLI: `mros` = `${CLAUDE_PLUGIN_ROOT}/scripts/mros`, run from the project folder, full path each time. `mros calc <name> --example` prints a sample input.

1. Inputs: M-A2 definition and value chain, M-B3 PESTEL. `mros registry show M-B4`; `mros kb search "<industry>"`.
2. Five forces: rivalry, new entrants, buyer power, supplier power (incl. intermediaries), substitutes (incl. do nothing/DIY/Excel). Store claims `mros claim add <ws> --phase F1 --stage M-B4 …`; rationale cites them: "высокая: <факт> [C0051]".
3. Life-cycle stage from series (`mros calc cagr …`), entries/exits, prices; implication: capture vs share-taking.
4. Profit pools: margin per value-chain link from filings or GAP; our link and who takes margin next to us.
5. KSF: 3–5 with evidence; can we meet each (yes / partly / no + reason).
6. Player economics for 3–5 players: gross margin, cost structure, ticket, deal cycle — reports, ГИР БО, investor decks, vacancies, pricing pages; missing = GAP.
7. Expert interviews (human): recruiting list + `methodology/templates/kits/interview-guide-expert.md` adapted to open GAPs; put in digest `next_inputs`; only if orchestrator asks `mros state set <ws> --phase F1 --status AWAITING_FIELD_DATA`. Ingest: `mros ingest <ws> interview <file> --segment expert --date YYYY-MM-DD --respondent R`.
8. Chart `stages/F1/data/five_forces.json` (type `five_forces`; per force `name`, `level`, `facts`, `note`; conclusion title; `source_ids`), embed via `chart` block. Digest per research-protocol.

## Output
Five-forces table (rating, 2+ fact claims, GAPs, chart); intermediaries with their take; life-cycle stage + implication; profit-pool map; 3–5 KSF; player-economics table; expert guide + recruiting list (findings only after ingest). Gate M-B4: money can be made, KSF clear and reachable.

## References
- `references/procedure.md` — full procedure with examples — read when a step above is unclear or for edge cases.
- `references/five-forces-fact-checklist.md` — read before rating any force: mandatory facts, sources, rating rules, chart JSON.
