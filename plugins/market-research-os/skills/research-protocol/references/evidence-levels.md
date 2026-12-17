# Evidence levels (иерархия доказательств)

Source: `docs/sources/end-to-end-research.md`, «Иерархия доказательств»; machine form `methodology/registry/evidence-levels.yaml`.

Rule: the strength of evidence is defined by what the person risks. At a gate the **highest level reached** counts, not the number of weak signals: a hundred likes do not equal one prepayment.

| Level | Name (RU) | What it is | Examples | Weight in the decision |
|---|---|---|---|---|
| 5 | Деньги | The person pays | Prepayment, paid pilot, LOI with amount and date, purchase | Maximum |
| 4 | Обязательство | The person risks time or reputation | Meeting with the decision maker, free pilot, intro to colleagues, access to own data | High |
| 3 | Наблюдаемое поведение | The person acts now | Click, sign-up, application, prototype use | Medium |
| 2 | Прошлое поведение | The person tells what they did | Last occurrence, current spend and workarounds from an interview | High for the problem, zero for the solution |
| 1 | Мнение | The person says what they think | "Great idea", likes, "would buy" in a survey | Almost zero |

Basis named in the document: Fitzpatrick's "commitment currencies" (The Mom Test) and Bland & Osterwalder's evidence-strength scale (Testing Business Ideas).

## How to assign `--level`

| Evidence | Level | Note |
|---|---|---|
| Official statistic, registry count, regulator text, company filing | 1–2 for customer questions; it is a market fact, not customer commitment | Use `--kind fact`; the level describes customer evidence, so keep it low unless the fact is itself behaviour (e.g. registered transactions = 3) |
| Analyst report estimate | 1 | `--kind estimate`; check methodology and definition |
| Review, forum post, social comment describing what the author did | 2, label «прокси» | Desk proxy, never passes a field gate |
| Review or post saying "I would buy / want this" | 1, label «прокси» | Opinion |
| Interview: last concrete occurrence, current spend | 2 | Field evidence (ingested) |
| Survey "would you buy" | 1 | Hypothetical, measures politeness |
| Landing-page click, sign-up, waitlist | 3 | Experiment (F5) |
| Meeting with the decision maker, free pilot, data access | 4 | |
| Prepayment, paid pilot, LOI with amount and date | 5 | An LOI without amount and date is level 1 (opinion dressed as commitment) |

## Desk proxy rules

- Desk voice-of-customer sources (`--type voice_of_customer`) are capped at level 2 and labelled «прокси» in the statement or note.
- Proxies generate hypotheses for F2 interviews; they do not confirm a problem, a price or demand.
- Report them separately from field evidence in «Доказательства».

## Gate reading

- State the maximum level reached per hypothesis, e.g. "максимальный уровень: 3 (заявки на лендинге) [C0041]".
- Level 2 is strong for "the problem exists and costs money" and worthless for "they will buy our solution".
- Volume never upgrades a level: 300 level-1 signals are still level 1.
