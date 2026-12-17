# Five forces: mandatory fact checklist

Each force needs the listed facts as claims (verbatim quotes from stored snapshots) before it may be rated. Minimum: two fact claims per force, at least one from a primary source where one exists. Fewer → rating `GAP` with what is missing.

## Rivalry intensity (интенсивность соперничества)

| Mandatory fact | Where to find | Reads as higher rivalry when |
|---|---|---|
| Number of players in the market definition | Registries (ЕГРЮЛ by OKVED), 2ГИС/Яндекс Карты counts, association member lists, competitor base from M-B6 | Many comparable players |
| Concentration: share of top 3–5 (revenues ÷ market via `mros calc`) | Filings (ГИР БО, annual reports), supply-side sizing | No dominant player, similar sizes |
| Market growth rate | M-B5 CAGR claim | Slow or no growth (share-taking) |
| Price competition evidence | Price ladders, promotions, discount history, media on price wars | Frequent discounting |
| Exit barriers | Specialized assets, long contracts, regulation | High exit barriers |

## Threat of new entrants (угроза новых игроков)

| Mandatory fact | Where to find | Reads as lower threat when |
|---|---|---|
| Capital needed to start | Filings, investor presentations, equipment prices, franchise terms | High |
| Licences / certification / СРО | Regulatory checklist (M-B3) | Long, costly, scarce |
| Access to channels | Intermediary terms, distribution contracts | Channels locked by incumbents |
| Recent entries and exits | Registry dates, media, funding announcements | Few successful recent entries |
| Scale / network effects / brand | Filings, review volumes, market shares | Strong economies of scale |

## Buyer power (сила покупателей)

| Mandatory fact | Where to find | Reads as higher power when |
|---|---|---|
| Buyer concentration | Official statistics, procurement data (zakupki), B2B registries | Few large buyers |
| Switching cost | Contract terms, integration requirements, reviews mentioning switching | Low switching cost |
| Price sensitivity / share of buyer's budget | Statistics on spend, interviews, reviews about price | High share of budget, commodity |
| Information availability | Comparison sites, aggregators, public prices | Prices easily compared |
| Backward integration threat | Buyers doing it in-house (DIY, own staff) | Common |

## Supplier power (сила поставщиков) — including platforms and intermediaries

| Mandatory fact | Where to find | Reads as higher power when |
|---|---|---|
| Key inputs and their supplier concentration | Filings, industry reports, supplier lists | Few suppliers of a critical input |
| **Intermediary / platform take**: commission, listing fees, ranking rules | Platform offer documents, seller terms, help pages | High commission, opaque ranking, no alternative channel |
| Share of demand passing through intermediaries | Filings, surveys, media | Most customers come via one platform |
| Supplier forward integration | Suppliers selling directly to end customers | Common |
| Cost of switching suppliers | Contracts, technical lock-in | High |

App stores, marketplaces, aggregators, classifieds and distributors are suppliers of demand. Treat them under this force and in profit pools.

## Threat of substitutes (угроза субститутов)

| Mandatory fact | Where to find | Reads as higher threat when |
|---|---|---|
| List of substitutes incl. do nothing / DIY / Excel / manual work | M-A2 substitutes, forums, reviews («прокси») | Many acceptable alternatives |
| Relative price/performance of substitutes | Price ladder, reviews, tests | Cheaper and good enough |
| Evidence customers use substitutes now | Forums, reviews (level ≤2, «прокси»), interviews later | Widespread |

## Rating rules

- `high` / `medium` / `low` only with ≥2 fact claims; cite them in the rationale.
- Conflicting facts → state both, explain, choose and lower the confidence; never average.
- The rating describes pressure on profitability in our market definition, not the general industry.
- After rating: one line "что это значит для решения".

## Chart data (`stages/F1/data/five_forces.json`)

```json
{
  "type": "five_forces",
  "title": "<вывод словами: где давление на маржу>",
  "subtitle": "оценка сил · число фактов в скобках",
  "source_ids": ["C0051", "C0052"],
  "data": {"forces": [
    {"name": "Соперничество", "level": "high", "facts": 3, "note": "<коротко>"},
    {"name": "Новые игроки", "level": "medium", "facts": 2},
    {"name": "Покупатели", "level": "low", "facts": 2},
    {"name": "Поставщики и платформы", "level": "high", "facts": 4},
    {"name": "Субституты", "level": "medium", "facts": 2}
  ]}
}
```

The schema allows only `low`/`medium`/`high`; a force rated GAP is left out of the chart and listed in «Пробелы и допущения».
