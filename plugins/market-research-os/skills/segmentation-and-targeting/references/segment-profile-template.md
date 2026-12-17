# Segment profile and scoring templates

## 1. Segment profile

| Field | Content | Evidence |
| --- | --- | --- |
| Name and defining rule | e.g. "Retail, 1–5 staff, reconciles statements manually monthly" | |
| Size, customers | count + year + geo | [C…] / [K…] |
| Size, money | customers × share with problem × frequency × ticket (bottom_up calc) | [K…] |
| Needs / JTBD | top 2–3 jobs and pains, with frequency from interviews or survey | [K…] |
| Current solutions | what they use now, incl. DIY | [K…] |
| Spend | current spend on the job, distribution not only mean | [K…] |
| Channels | where they search and buy; who reaches them | [K…] |
| Willingness to pay | price range from pricing-research, or GAP | [K…] |
| Decision maker / payer | role(s) | [C…] |
| n behind the profile | interviews N / survey n (flag <100, <30) | |
| Confidence and gaps | | |

## 2. B2B nesting worksheet (Bonoma–Shapiro)

| Layer (outer → inner) | Variables | Available data | Used? |
| --- | --- | --- | --- |
| Firmographics | industry, size, geo | registries, b2b_database | |
| Operating characteristics | technology used, user/non-user status, capabilities | survey, interviews | |
| Purchasing approach | centralized/decentralized buying, power structure, policies, criteria | survey, interviews | |
| Situational factors | urgency, order size, application | interviews | |
| Personal characteristics | decision maker's risk attitude, loyalty | interviews | |

## 3. Attractiveness scoring (weights written before scoring)

| Criterion | Weight | Seg A score (1–5) | Evidence | Seg B score | Evidence |
| --- | --- | --- | --- | --- | --- |
| Size | | | | | |
| Growth | | | | | |
| Need acuity | | | | | |
| Ability to pay | | | | | |
| Channel access | | | | | |
| Competition intensity (5 = weak competition) | | | | | |
| Fit with our competences | | | | | |

Scoring anchors: write what 1, 3 and 5 mean for each criterion before scoring (for example need acuity 5 = problem in top-3 for ≥60% of interviews and spend observed). Scores without evidence are assumptions.

## 4. GE-McKinsey matrix

| Our strength ↓ / Attractiveness → | Low | Medium | High |
| --- | --- | --- | --- |
| High | selective | invest / grow | invest / grow (beachhead candidates) |
| Medium | harvest | selective | invest / grow |
| Low | exit | harvest | selective |

Chart data for `table_heat` (`data/segment_scoring.json`):

```json
{"type": "table_heat", "title": "Сегмент A сильнее по остроте и доступу", "subtitle": "Оценки 1–5, веса заданы до оценки", "source_note": "Оценки команды по доказательствам [C…]/[K…]",
 "data": {"columns": ["Размер", "Рост", "Острота", "Платёжеспособность", "Канал", "Конкуренция", "Соответствие"],
          "rows": [{"label": "Сегмент A", "values": [3, 3, 5, 4, 4, 3, 4]},
                   {"label": "Сегмент B", "values": [5, 2, 2, 3, 2, 2, 3]}],
          "scale": "sequential"}}
```

(Values above illustrate the format only; real values come from the scoring table, each backed by evidence. No hand-summed totals: the CLI has no weighted-sum calculator, so the matrix placement is an explicit assessment.)

## 5. Kotler criteria check

| Segment | Measurable | Substantial | Accessible | Differentiable | Actionable | Pass |
| --- | --- | --- | --- | --- | --- | --- |

## 6. Beachhead decision

- Primary segment and why we can become a noticeable player there.
- Access channel with evidence (a channel test, a partner, a community, a registry).
- Next 1–2 segments and what they reuse (product, channel, references).
- What evidence would make us change the choice.
