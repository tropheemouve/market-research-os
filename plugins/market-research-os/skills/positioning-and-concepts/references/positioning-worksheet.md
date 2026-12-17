# Positioning worksheet

Work top to bottom. Each row cites claim IDs; an empty cell is a GAP, not a guess.

## 1. Value Proposition Canvas fit table (F4)

| Customer job / pain / gain | Claim (F2–F3) | Evidence level | Pain reliever / gain creator | Fit? |
| --- | --- | --- | --- | --- |
| Pain: ... | [C....] | 2 | ... | yes / partial / no |
| Gain: ... | [C....] (pain it rests on) | 2 | ... | yes / partial / no |

Rule: a gain creator with no pain claim in column 2 is removed or kept as `kind=assumption`.

## 2. Solution backlog (D6)

| # | Option | Type | Pain addressed | Replaces (alternative) | Effort | Impact | Chosen? |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | ... | product | [C....] | Excel | weeks | high | |
| 2 | ... | service | [C....] | agency / freelancer | days | medium | |
| 3 | ... | no-code | [C....] | manual process | days | medium | |

Minimum three fundamentally different mechanisms; at least one service and one no-code option.

## 3. Concept-test plan (M-C11)

| Item | Choice |
| --- | --- |
| Design | monadic (one concept per respondent, one cell per concept) / sequential monadic (rotated order, carry-over noted) |
| Cells | concept A, concept B, (C, D), current alternative as control |
| Cell size | from `mros calc sample_size`; the docs' guidance is ≥100 responses per group |
| Metrics | purchase intent top-2-box; uniqueness; believability; need fit |
| Reading | rank concepts against each other, the control and the category benchmark; intent is never a buyer share |
| Benchmark | category norm from a stored source or kb benchmark entity; if none found, GAP |

## 4. Dunford's five components (do these before the statement)

| Component | Question | Answer | Claims |
| --- | --- | --- | --- |
| Competitive alternatives | What would the best-fit customers honestly do if we did not exist? Include «ничего не делать», Excel, hiring someone. | | |
| Unique attributes | What can we do that those alternatives cannot? Is it provable? | | |
| Value | What does each attribute enable for the customer (money, time, risk)? | | |
| Target customers | Which customers care most about that value? Observable traits, not demographics alone. | | |
| Market category | Which category frame makes the value obvious? Head-to-head, a sub-segment, or a new category (hardest)? | | |

Optional sixth: a relevant trend, only if it makes the value more urgent and is sourced.

## 5. Moore positioning statement (summary artifact)

«Для [сегмент], которым нужно [потребность], [продукт] — это [категория], который [ключевая выгода]. В отличие от [альтернатива], мы [отличие]».

Fill every bracket from the table above; the statement summarises the components and never replaces them. Dunford considers fill-in statements secondary — it is the internal summary, not customer copy.

## 6. Message test (behavioural)

| Variant | Promise (one variable changed) | Channel | Impressions | Clicks | CTR | Leads | Lead conversion | Calc |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M1 | ... | ... | | | | | | [K....] |

3–5 variants. Winner = higher CTR and lead conversion with non-overlapping intervals (`mros calc proportion_ci`); otherwise «нет значимого победителя».

## 7. Messaging house

```
Главное обещание: ...
├── Опорное сообщение 1: ...   Доказательство: [C....] (уровень N)
├── Опорное сообщение 2: ...   Доказательство: [C....] (уровень N)
└── Опорное сообщение 3: ...   Доказательство: [C....] (уровень N)
```
