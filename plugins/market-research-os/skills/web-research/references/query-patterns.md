# Query patterns

Placeholders: `<термин>` = the term the source itself uses; `<год>` = the data year; `<регион>` = geo. Write one RU and one EN variant when the market is Russian. Start narrow (domain + term + year), widen only if nothing comes back.

## Operators

| Operator | Use | Example |
|---|---|---|
| `site:` | Restrict to a primary publisher | `ввод жилья <год> site:rosstat.gov.ru` |
| `filetype:pdf` / `filetype:xlsx` | Reports, statistical tables, presentations | `<термин> годовой отчёт <год> filetype:pdf` |
| `intitle:` | Titles of reviews, reports, tables | `intitle:"обзор рынка" <термин> <год>` |
| `"…"` | Exact phrase: document titles, table names, standard numbers | `"СП 70.13330"` |
| `-` | Exclude noise | `<термин> рынок -вакансия -купить` |
| Year words | Freshness and period | `за <год> год`, `итоги <год>`, `по итогам 9 месяцев`, `2025 forecast` |

Search engines differ in operator support; if an operator returns nothing, retry without it before concluding anything.

## By source type

**official_stat**
- RU: `<термин> <регион> <год> site:fedstat.ru` · `<термин> статистика site:rosstat.gov.ru filetype:xlsx` · `<показатель> ЕМИСС`
- EN: `<indicator> <country> <year> site:ec.europa.eu/eurostat` · `<indicator> site:data.worldbank.org`

**industry_report**
- RU: `обзор рынка <термин> <год> filetype:pdf` · `<ассоциация> <термин> аналитика <год>` · `<термин> объём рынка методика`
- EN: `<market> market size <year> methodology` · `<association> annual report <year> pdf`

**company_data**
- RU: `<компания> выручка <год> бухгалтерская отчётность` · `<компания> годовой отчёт filetype:pdf` · `<компания> вакансии` · `ИНН <компания>`
- EN: `<company> annual report <year> pdf` · `<company> 10-K segment revenue` · `<company> investor presentation <year>`

**digital_demand**
- Google Trends: compare the job term and the solution term over 5 years (trend vs fad).
- Яндекс Вордстат: human task — list the query cluster in `next_inputs`.

**voice_of_customer** (level ≤2, «прокси»)
- RU: `<конкурент> отзывы` · `site:forumhouse.ru <задача>` · `<задача> как решить форум` · `<конкурент> 2ГИС отзывы` · `<задача> site:vk.com`
- EN: `<competitor> reviews site:g2.com` · `site:reddit.com <job> alternative`

**competitor_ads**
- Meta Ad Library / Google Ads Transparency Center: search by advertiser name; record the date range and country.

**b2b_database**
- RU: `реестр <тип организаций> <регион>` · `<тип> site:zakupki.gov.ru` · `ОКВЭД <код> количество организаций <регион>`
- EN: `<industry> registry <country>` · `list of <type> companies <country> association members`

**regulation**
- RU: `"ГОСТ <номер>" site:docs.cntd.ru` · `<вид деятельности> лицензия требования` · `<термин> постановление правительства <год>` · `<термин> разъяснение Минстрой`
- EN: `<activity> licence requirements <country>` · `<regulation> official journal`

**media**
- RU: `<термин> <год> site:rbc.ru` (or other business media) — then follow to the primary source quoted.

## By stage

| Stage | What you look for | Typical first queries |
|---|---|---|
| M-B3 | PESTEL factors, regulation, trends, why now, macro | regulation queries; `<термин> тренд <год>`; ЦБ key rate / inflation; Google Trends 5-year |
| M-B4 | Five-forces facts, player economics, intermediaries | company filings; `<посредник> комиссия <термин>`; vacancies; association reports |
| M-B5 | Base N, shares, frequency, price, player revenues, CAGR series | fedstat/rosstat tables; ГИР БО revenues; Авито/2ГИС counts; price pages |
| M-B6 / D2 | Competitor list, prices, messages, reviews | `<задача> сервис`, `<конкурент> цены`, review queries, ad libraries |

## When a query fails

1. Rephrase with the source's vocabulary (official indicator name, OKVED code, standard number).
2. Switch language.
3. Drop one constraint (year, filetype).
4. Search for the publisher's catalogue page instead of the number.
5. Still nothing after budget: GAP, "not found in N searches", with the queries listed in `next_inputs`.
