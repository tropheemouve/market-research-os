# Price question wording

Always show the concept first: what the product does, for whom, the unit (per user / per order / per company), the billing period and the currency. Ask the same unit and period in every question. Keep the questions in this order. Use open numeric fields, not pre-set ranges.

## Van Westendorp (Price Sensitivity Meter)

| Code (codebook column) | Русский | English |
| --- | --- | --- |
| `too_cheap` | При какой цене за [единицу, период] этот продукт будет настолько дешёвым, что вы усомнитесь в его качестве? | At what price per [unit, period] would this product be so cheap that you would doubt its quality? |
| `cheap` | При какой цене вы сочтёте этот продукт выгодной покупкой — хорошей ценой за то, что вы получаете? | At what price would you consider this product a bargain — a great buy for the money? |
| `expensive` | При какой цене продукт начнёт казаться дорогим, но вы всё ещё будете рассматривать покупку? | At what price would this product start to seem expensive, but you would still consider buying it? |
| `too_expensive` | При какой цене продукт будет настолько дорогим, что вы точно не станете его покупать? | At what price would this product be so expensive that you would not consider buying it? |

Rules:

- Validate `too_cheap ≤ cheap ≤ expensive ≤ too_expensive`; the calculator counts violations (INCONSISTENT_RESPONSES). Report exclusions; do not silently edit answers.
- n ≥ 100 per segment (the calculator warns below 100).
- Calc input: `{"csv": "field/surveys/<name>.csv", "currency": "RUB"}` or `{"rows": [{"too_cheap": 300, "cheap": 600, "expensive": 1200, "too_expensive": 2000}], "currency": "RUB"}`.
- Output: OPP (too cheap ∩ too expensive), IPP (cheap ∩ expensive), PMC, PME; range of acceptable prices = [PMC, PME]. Perception, not demand.

## Gabor-Granger

Show 4–6 price points within the plausible corridor (from the ladder and value ceiling). Start either from a randomized point or from the highest, moving down on "no" (record which design; do not mix).

| Русский | English |
| --- | --- |
| Если бы этот продукт стоил [цена] руб. за [единицу, период], насколько вероятно, что вы купили бы его? (Точно купил бы / Скорее купил бы / Затрудняюсь ответить / Скорее не купил бы / Точно не купил бы) | If this product cost [price] per [unit, period], how likely would you be to buy it? (Definitely would / Probably would / Not sure / Probably would not / Definitely would not) |

Rules:

- Share at a price = top-2-box ("definitely" + "probably"), or top-1-box for a conservative read; state which. Compute shares with `mros calc crosstab` (row = answer, col = price shown) or `proportion_ci`, not by hand.
- Calc input: `{"points": [{"price": 500, "share": 0.62}, {"price": 900, "share": 0.41}]}` with shares taken from those calcs (cite them).
- Stated intent overstates purchase; treat the revenue-maximizing price as a hypothesis for a behavioural test.

## Never use

| Wording | Why |
| --- | --- |
| Сколько вы готовы заплатить? / How much would you pay? | Direct WTP question: opinion, anchors on nothing, random numbers |
| Вы бы купили это за 990 руб.? (без описания ценности) / Would you buy this for 990? (no concept) | Price without context of value |
| Это дешевле, чем у [конкурента] — купите? / It is cheaper than [competitor] — would you buy? | Leading; anchors on a competitor |

## Behavioural price checks (bridge to D7 experiments)

- Landing-page price A/B: same page and message, only the price differs; metric = click on "buy"/"request" or prepayment; prepare with `methodology/templates/kits/landing-smoke-test.md`.
- Preorder at the target price: money = level 5.
- Pilot negotiations with a real price list: signed pilot or LOI with amount and date = level 4–5; LOI without amount and date = opinion.
