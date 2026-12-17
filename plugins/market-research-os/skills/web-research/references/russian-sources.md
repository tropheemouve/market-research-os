# Source map: Russia and global

Starting points, not guarantees: availability, URLs and coverage change. Verify every page by fetching it; if a portal is unreachable, follow the fetch escalation and record a GAP. `type` = `--type` for `mros source add`.

## Russia

| Source | type / tier | Good for | Cautions |
|---|---|---|---|
| Росстат (rosstat.gov.ru) | official_stat / primary | Population, households, incomes, prices (CPI), construction, retail turnover, enterprise counts | Tables are often xlsx/doc; note the table name, period and methodology note; revisions happen |
| ЕМИСС (fedstat.ru) | official_stat / primary | Official indicator series by region and year (time series for CAGR) | Indicator definitions differ from media usage; copy the indicator name and unit exactly |
| ЕРЗ.РФ (erzrf.ru) | industry_report / secondary | Developers, projects under construction, rankings of developers in housing | Aggregator of project declarations; check its methodology and date of the slice |
| ДОМ.РФ and наш.дом.рф | official_stat / primary (state institution) | Housing construction, project declarations, mortgage and escrow analytics | Analytical reviews may be estimates: kind=estimate |
| ЦБ РФ (cbr.ru) | official_stat / primary | Key rate, inflation expectations, exchange rates, mortgage lending statistics, banking sector data | Use the official exchange rate on the claim's date for conversions (via a claim + `mros calc`) |
| Минстрой России (minstroyrf.gov.ru) | regulation / primary | Construction regulation, normative acts, programmes, official explanations | Draft acts are not law; record status and date |
| docs.cntd.ru (Кодекс/Техэксперт) | regulation / secondary (reproduces the text) | Text and status of ГОСТ, СП, СНиП, federal laws | Check «действующий / недействующий» and the edition date; where the official publisher text is reachable, prefer it |
| ЕГРЮЛ (egrul.nalog.ru), ГИР БО (bo.nalog.ru) | company_data / primary | Legal entity facts, registration, OKVED; filed financial statements (revenue, profit) | Revenue of a legal entity ≠ revenue in your market segment |
| Rusprofile and similar ЕГРЮЛ-derived services | company_data / secondary | Quick view of revenue, headcount bands, affiliates, OKVED for supply-side sums | Derived data; for decision-critical revenue confirm in ГИР БО or the company's own report |
| hh.ru and company career pages | company_data / primary (the posting itself) | Player economics signals: roles, salaries, team growth, tools used | A vacancy is a signal, not a headcount |
| zakupki.gov.ru (госзакупки) | b2b_database / primary | B2B/B2G demand: tenders, contract prices, buyers | Only the public-procurement slice of demand |
| Отраслевые ассоциации, союзы, СРО | industry_report / secondary | Market estimates, member lists, conference materials, industry problems | Members' interests shape numbers; check method and definition |
| Деловые СМИ (РБК, Коммерсантъ, Ведомости, Интерфакс, отраслевые издания) | media / secondary | Leads to primary data, company statements, deals | Retelling: go to the cited primary source |
| forumhouse.ru and other topical forums | voice_of_customer / secondary | Customer language, workarounds, problems, prices people paid (past behaviour) | «прокси», level ≤2; selection bias toward enthusiasts and complaints |
| Яндекс Карты, 2ГИС (reviews, organization cards) | voice_of_customer / secondary; company_data for counts of organizations | Review mining for local services; counting providers in a city (supply side) | Card counts include closed or duplicate entries; reviews are «прокси» |
| Авито (avito.ru) | company_data / secondary | Supply side: number of listings, asking prices, offer structure | Asking price ≠ transaction price; listings duplicate; record the date and filter |
| VK (communities, posts, comments) | voice_of_customer / secondary | Communities by topic, questions customers ask, competitor communication | «прокси»; community size ≠ active audience |
| Telegram channels (search via catalogues such as tgstat.ru) | media / voice_of_customer, secondary | Industry news, practitioner chats, competitor announcements | Unverified; channels quote each other; find the primary |
| Яндекс Вордстат (wordstat.yandex.ru) | digital_demand / secondary | Search demand and seasonality in Russia | Requires a logged-in human: a **human task** → `next_inputs`; result ingested with `--via human` |

Advertising in Russia: Meta Ad Library does not cover Russian-only advertisers on Yandex/VK. If no public ad library is reachable for a channel, observe ads through ordinary search result pages where possible and mark the coverage limit; absence of observed ads is "not found", not "no ads".

## Global

| Source | type / tier | Good for | Cautions |
|---|---|---|---|
| Eurostat | official_stat / primary | EU country series: enterprises, households, prices, trade | Check NACE/COICOP code and break in series |
| World Bank Open Data | official_stat / primary | Macro series: GDP, population, PPP, inflation | Model-based estimates for some countries |
| OECD Data | official_stat / primary | Comparable country indicators | Member-country coverage only |
| National statistics offices (TÜİK, Statistics Canada, others) | official_stat / primary | Country base numbers for bottom-up | Use the national definition, note it |
| Company filings (annual reports, SEC EDGAR, Companies House, investor presentations) | company_data / primary | Revenue, segment revenue, margins, customer counts for supply-side and player economics | Segment definitions differ from your market; note currency and fiscal year |
| Statista, Euromonitor, IBISWorld, Gartner (previews, press quotes) | industry_report / secondary | Pointers to original sources and definitions | Free previews: methodology hidden, growth often inflated → `--confidence low`, never the only source for CAGR |
| Google Trends, Keyword Planner, Similarweb, Semrush/Ahrefs, Sensor Tower | digital_demand / secondary | Trend vs fad (5-year view), relative demand, traffic | Relative indices, not volumes; several need accounts → human task |
| G2, Capterra, App Store, Google Maps, Trustpilot, Reddit | voice_of_customer / secondary | Review mining (100–300 reviews in M-B6) | «прокси», level ≤2 |
| Meta Ad Library, Google Ads Transparency Center | competitor_ads / primary | Competitor creatives, messages, duration of campaigns | Coverage by country and advertiser varies |
| LinkedIn Sales Navigator, industry registries and catalogues | b2b_database / secondary | Counting B2B buyers (N) | Requires account → human task; registry is better when public |
