# Metrics glossary

Condensed from `docs/sources/basic-theory.md` (Metrics) with Russian names kept for reports. Use it to choose the 90-day metrics that confirm or revert the decision and the success metrics in the PRD.

## North Star Metric (NSM)

One metric that reflects the main value the user gets and is directly tied to sustainable business growth; it aligns marketing, product and engineering.

Steps:
1. Understand user value: "if the product disappeared tomorrow, what would users lose?"
2. Identify business growth drivers: the value must be inseparable from revenue growth.
3. Check the three criteria of a good NSM: reflects user value (not just money); linked to business growth; measurable and controllable by the product team.
4. Compress to one metric: a compass for the metric system (input metrics, AARRR, frameworks), aggregate rather than vanity (not raw DAU).

Practical formula: write the core value statement → find the leading indicator that the value was delivered → confirm it correlates with long-term growth → test: if NSM rises, do revenue, retention and growth rise too?

Examples from the source: Spotify — listening time; Airbnb — nights booked; Slack — messages sent per week; LinkedIn — useful professional connections; Zoom — meeting minutes.

Input metrics (поддерживающие метрики) drive the NSM. Airbnb example from the source: NSM = nights booked; inputs = search-to-booking conversion, host retention, average number of active hosts.

## Business metrics

| Metric | Название (RU) | Measures | Related to |
| --- | --- | --- | --- |
| Revenue | Выручка | Money the product brings | ARPU/ARPPU, MAU/DAU |
| Profit | Прибыль | Income minus costs | Revenue, unit economics |
| LTV | Пожизненная ценность клиента | What a customer brings over the relationship | LTV = ARPU × retention × gross margin |
| CAC | Стоимость привлечения клиента | Cost to acquire one customer | LTV/CAC ratio |
| ROI | Рентабельность инвестиций | Return on investment | Revenue, profit |
| MRR / ARR | Ежемесячная / годовая регулярная выручка | Recurring revenue stream | Retention, churn |

## Customer metrics

| Metric | Название (RU) | Measures | Related to |
| --- | --- | --- | --- |
| DAU / WAU / MAU | Дневная / недельная / месячная активная аудитория | Unique active users | Stickiness, retention |
| Stickiness (DAU/MAU) | Липкость продукта | Share returning daily | Retention, engagement |
| Retention rate | Удержание | Share still using after N days/months | Inverse of churn |
| Churn rate | Отток | Share who stopped using | Inverse of retention |
| Activation rate | Активация | Share reaching the key action (aha moment) | Retention, conversion |
| Engagement | Вовлечённость | Depth and frequency of use | DAU/MAU, retention |

## Product metrics

| Metric | Название (RU) | Measures | Related to |
| --- | --- | --- | --- |
| Conversion rate (CR) | Конверсия | Share completing a funnel step | Revenue, activation |
| CTR | Кликабельность | Share of clicks on an element | Conversion |
| Bounce rate | Отказы | Share leaving after one action | Engagement |
| Time to Value (TTV) | Время до ценности | Time until the user gets value | Retention, activation |
| NPS | Индекс лояльности | Willingness to recommend | Retention, churn |
| CSAT | Индекс удовлетворённости | Rating of a specific experience | Retention |
| CES | Индекс усилий клиента | How easy it is to reach the goal | Conversion, retention |

## Qualitative metrics

| Metric | Название (RU) | Measures | Related to |
| --- | --- | --- | --- |
| User feedback | Отзывы пользователей | Qualitative comments | Interpreting NPS, CSAT |
| Usability testing | Тестирование удобства | How people actually use the product | Activation, retention |
| Customer interviews | Интервью | Deep insight into problems | Discovery, hypotheses |

## Frameworks

| Framework | Название (RU) | What it covers |
| --- | --- | --- |
| AARRR (Pirate Metrics) | Acquisition, Activation, Retention, Revenue, Referral | The whole growth funnel, built from the key product metrics |
| HEART (Google) | Happiness, Engagement, Adoption, Retention, Task success | UX metrics, combining qualitative and quantitative signals |

## Choosing 90-day metrics

| Decision | Confirming metric (example type) | Reverting signal |
| --- | --- | --- |
| Go on channel X | CAC per channel ≤ the F7 ceiling [K…] | CAC above the ceiling for N consecutive weeks |
| Go on retention assumption | Month-1/Month-3 cohort retention ≥ the F7 assumption | Retention below the pessimistic scenario |
| Go on value | Activation rate and TTV against the F5 concierge baseline | Activation below the threshold written at launch |

Thresholds are written before launch and come from F7 scenarios and F0 criteria; none of them is a universal benchmark.
