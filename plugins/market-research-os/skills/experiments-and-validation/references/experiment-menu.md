# Experiment menu (ordered by evidence strength)

Run cheaper, weaker tests first only to decide whether a stronger one is worth running. The gate counts the highest level reached.

| Experiment | What it checks | Minimum setup (prepared by the agent, run by humans) | Metrics | Max level | Typical trap |
| --- | --- | --- | --- | --- | --- |
| Concept test (monadic) | Which of 2–4 concepts goes into behavioural tests | Concept cards, one cell per concept + control, screener | Top-2-box intent, uniqueness, believability, need fit | 1 | Reading intent as a buyer share |
| CustDev session with prototype | Whether the solution addresses the pain the way people work | Problem interview guide + clickable sketch | Observed reactions, objections, the last real case | 2 (problem) / 3 if they use it | Pitching instead of observing |
| Smoke test | Demand at a shown price | Landing with price and one CTA, ads in 2–3 channels, tracking events, stop date (`landing-smoke-test.md`) | Impressions, clicks, CTR, leads, lead conversion, CPC, CPL | 3 | No price on the page; several variables at once |
| Message test | Which promise pulls | 3–5 variants, one variable each, same channel and budget | CTR, lead conversion | 3 | Choosing by likes |
| Fake door | Interest in a feature or plan that does not exist yet | Button / plan in a live product or landing, honest "coming soon" follow-up | Click rate on the door, follow-up sign-ups | 3 | No honest disclosure after the click |
| Usability test | Whether users complete key tasks | Prototype, 5–8 segment users, task script | Task success, time on task, errors, stall points | 3 | Testing on colleagues |
| Concierge MVP | Value when delivered manually | 5–10 customers, the team does the job by hand | Repeat use, time given, data access, referrals | 4 | Scaling before the manual version works |
| Wizard of Oz MVP | Value behind a product-like front end | Front end + humans behind it, 5–10 customers | Same as concierge + willingness to continue | 4 | Hiding that it is manual when it matters to consent |
| Free pilot / intro to decision-maker | Commitment of time and reputation | Pilot agreement, meeting with ЛПР, intro to colleagues | Meetings held, pilots started, intros made | 4 | Counting "interested" emails as meetings |
| LOI with amount and date | Commitment to pay | LOI template with amount, date, conditions | Signed LOIs, total amount | 5 | LOI without amount and date = level 1 |
| Preorder / prepayment | Money | Checkout at the target price, refund policy | Paid preorders, conversion from lead | 5 | Discount so deep it tests the discount |
| Paid pilot | Money and real use | Pilot contract with price and success criteria | Signed pilots, revenue, renewal intent | 5 | Pilot price unrelated to the target price |

## Test card (XYZ)
```
Гипотеза №: H__   Фаза: F5   Риск: ценность / цена / канал / реализуемость
Мы верим, что ...
Чтобы проверить, мы ...
Измеряем ...
Мы правы, если как минимум X% из Y сделают Z   (записано до запуска: YYYY-MM-DD)
Срок и бюджет теста: ...
```

## Learning card
```
Гипотеза №: H__
Мы верили, что ...
Мы наблюдали ... (данные и уровень доказательства 1–5)
Мы поняли, что ...
Поэтому мы ... (продолжаем / меняем / останавливаем)
```
Then convert to JSON and run `mros ingest <ws> experiment <learning-card.json>`.

## Channel data to capture in every paid test
| Channel | Spend | Impressions | Clicks | CPC | Leads | CPL | Customers | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
Compute every ratio with `mros calc`; leave cells empty (GAP) rather than estimating.
